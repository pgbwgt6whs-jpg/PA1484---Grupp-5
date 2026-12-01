import sys
import time
import json
import lvgl as lv
import network
import urequests

from board_lvgl import start_board
from debug_log import log


from secrets import WIFI_SSID, WIFI_PASSWORD, TRAFIKLAB_API_KEY

API_BASE = "https://realtime-api.trafiklab.se/v1"
# These are name-search paths, not stop IDs. The stop IDs come from Stop Lookup.
# Stop IDs from Trafiklab Stop Lookup

STATUS_CHECK_INTERVAL_MS = 2000

TRANSPORT_MODES = {"Bus": "BUS", "Train": "TRAIN", "Ferry": "BOAT", "All": None}


class Application:
    def __init__(self):
        self.display, self.touch, self.handler = start_board()
        self.tile2_dark = False
        self.transport_type = "All" # Stores the currently selected transportation type, where "All" is used as the default value.
        self.stop_names = []
        self.stop_ids = {}
        self.selected_stop = ""
        self.saved_stop = ""

        """US4.3: track the outcome of the latest API request"""
        self.live_data_status = "Not requested yet"
        self.last_data_update_ms = None

        self.load_settings()

        self.create_ui()
        self.connect_wifi()
        self.load_stop_names()
        self.update_connection_status() 
        if self.selected_stop:
            self.update_departure_screen()
        self.last_departure_update = time.ticks_ms()
        self.auto_update_timer = lv.timer_create(self.auto_update_departures, 60000, None)  #Automaticallt update departures every 60 seconds
        log("student application ready")


    @staticmethod
    def apply_tile_colors(tile, label, dark):
        tile.set_style_bg_opa(lv.OPA.COVER, 0)
        tile.set_style_bg_color(lv.color_hex(0x000000 if dark else 0xFFFFFF), 0)
        label.set_style_text_color(lv.color_hex(0xFFFFFF if dark else 0x000000), 0)

    def on_tile2_clicked(self, _event):
        self.tile2_dark = not self.tile2_dark
        self.style_departure_screen()

    def style_departure_screen(self):
            #Apply the selected color theme to the departure board
            dark = self.tile2_dark
            bg = 0x0B1324 if dark else 0xF3F6FC
            card_bg = 0x1B2B43 if dark else 0xFFFFFF
            fg = 0xFFFFFF if dark else 0x152338
            muted = 0xB7C7DA if dark else 0x53657A
    
            self.tile2.set_style_bg_opa(lv.OPA.COVER, 0)
            self.tile2.set_style_bg_color(lv.color_hex(bg), 0)
            self.departure_title.set_style_text_color(lv.color_hex(fg), 0)
            self.departure_stop_label.set_style_text_color(lv.color_hex(muted), 0)
            self.departure_info_label.set_style_text_color(lv.color_hex(muted), 0)
            for label in self.departure_headers:
                label.set_style_text_color(lv.color_hex(muted), 0)
            for row in self.departure_rows:
                row["panel"].set_style_bg_color(lv.color_hex(card_bg), 0)
                for column in ("time", "line", "destination"):
                    row[column].set_style_text_color(lv.color_hex(fg), 0)
                # A status is easier to scan with a separate color.
                status_text = row["status_text"]
                if status_text.startswith("Delayed"):
                    status_color = 0xF9BF65 if dark else 0xA76411
                elif status_text == "Cancelled":
                    status_color = 0xFF8C94 if dark else 0xB42332
                elif status_text == "On time":
                    status_color = 0x60E0B5 if dark else 0x117D57
                else:
                    status_color = muted
                row["status"].set_style_text_color(lv.color_hex(status_color), 0)
    
    def create_ui(self):
        'Function: Creates UI'
        self.tileview = lv.tileview(lv.screen_active())
        self.tileview.set_size(600, 450)
        self.tileview.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)

        # Creates the three main screens as tiles
        self.tile1 = self.tileview.add_tile(0, 0, lv.DIR.RIGHT) # Tile 1 can be swiped to the right.
        self.tile2 = self.tileview.add_tile(1, 0, lv.DIR.LEFT | lv.DIR.RIGHT) # Tile 2 is located between tile 1 och tile 3, so navigation is allowed in both directions.
        self.tile3 = self.tileview.add_tile(2, 0, lv.DIR.LEFT | lv.DIR.RIGHT) # Tile 3 is the settings screen, so it can be swiped back to tile 2 and swiped to tile 4.
        self.tile4 = self.tileview.add_tile(3,0, lv.DIR.LEFT)

        self.tile1_label = lv.label(self.tile1)
        Intro_text = ("Public Transportation Information\n"
            "Version 2.0\n"
            "Grupp 5\n"
            "Members: Mette, Emily, \nSedra, Elsa & Ayat"
            "\nAll data is provided\nby TrafikLab")
        
        self.tile1_label.set_text(Intro_text)
        self.tile1_label.set_style_text_font(lv.font_montserrat_28, 0)
        self.tile1_label.center()
        self.apply_tile_colors(self.tile1, self.tile1_label, False)
        
        
        """US1.2B: Creating a departure screen """
        self.departure_title = lv.label(self.tile2)
        self.departure_title.set_text("DEPARTURES")
        self.departure_title.set_style_text_font(lv.font_montserrat_28, 0)
        self.departure_title.align(lv.ALIGN.TOP_LEFT, 18, 12)
        self.tile2_label = self.departure_title  # Compatibility with older UI code.

        """US4.2: a dedicated button makes a fresh request on demand."""
        self.refresh_button = lv.button(self.tile3)
        self.refresh_button.set_size(118, 42)
        self.refresh_button.align(lv.ALIGN.TOP_RIGHT, -18, 10)
        self.refresh_button_label = lv.label(self.refresh_button)
        self.refresh_button_label.set_text("Refresh")
        self.refresh_button_label.center()
        self.refresh_button.add_event_cb(self.on_manual_refresh, lv.EVENT.CLICKED, None)

        self.departure_stop_label = lv.label(self.tile2)
        self.departure_stop_label.set_width(560)
        self.departure_stop_label.set_text(self.selected_stop)
        self.departure_stop_label.align(lv.ALIGN.TOP_LEFT, 20, 62)

        self.departure_headers = []
        for name, x in (("TIME", 28), ("LINE", 115), ("DESTINATION", 200), ("STATUS", 434)):
            header = lv.label(self.tile2)
            header.set_text(name)
            header.align(lv.ALIGN.TOP_LEFT, x, 101)
            self.departure_headers.append(header)

        # Fixed positions mean the columns line up with any font.
        self.departure_rows = [] # Stores the departure rows as a list of dictionaries, where each dictionary contains the panel and labels for a single departure row 
        for index in range(6): # Creates six departure rows, each with a panel and labels for time, line, destination and status
            panel = lv.obj(self.tile2) # Creates a panel for each depature row
            panel.set_size(568, 42)
            panel.align(lv.ALIGN.TOP_LEFT, 16, 127 + index * 46) # Positions each panel below the previous one, with a vertical spacing of 46 pixels 
            panel.set_style_bg_opa(lv.OPA.COVER, 0) # Sets the background opacity of the panel to fully opaque 
            panel.set_style_radius(8, 0) # Sets the corner radius of the panel to 8 pixels, giving it rounded corners 
            panel.set_style_border_width(0, 0) 
            panel.remove_flag(lv.obj.FLAG.SCROLLABLE) 
            panel.remove_flag(lv.obj.FLAG.CLICKABLE) # Removes the scrollable and clickable flags from the panel 

            row = {"panel": panel, "status_text": ""} 
            for column, x in (("time", 10), ("line", 98),("destination", 182), ("status", 417)): # Defines the x-coordinates for each column in the departure row
                label = lv.label(panel)
                label.set_text("")
                label.align(lv.ALIGN.TOP_LEFT, x, 11)
                row[column] = label
            self.departure_rows.append(row)

        self.departure_info_label = lv.label(self.tile2) 
        self.departure_info_label.set_width(560)
        self.departure_info_label.set_text("Waiting for Trafiklab...")
        self.departure_info_label.align(lv.ALIGN.TOP_LEFT, 20, 413)

        self.style_departure_screen() # Applies the selected color theme to the departure screen 
        self.tile2.add_flag(lv.obj.FLAG.CLICKABLE)
        self.tile2.add_event_cb(self.on_tile2_clicked, lv.EVENT.CLICKED, None)


        """US3.1: Create a Settings Screen"""
        # Creates the title for the settings screen. 
        self.settings_title = lv.label(self.tile3)
        self.settings_title.set_text("Settings")
        self.settings_title.set_style_text_font(lv.font_montserrat_28, 0) # Sets the front size of the settings title.
        self.settings_title.align(lv.ALIGN.TOP_MID, 0, 30) # Positions the title at the top center of the screen.

        """US4.3: two independently updated labels on the Settings screen."""
        self.wifi_status_label = lv.label(self.tile3)
        self.wifi_status_label.set_width(160)
        self.wifi_status_label.align(lv.ALIGN.TOP_LEFT, 50, 78)

        self.live_data_status_label = lv.label(self.tile3)
        self.live_data_status_label.set_width(350)
        self.live_data_status_label.align(lv.ALIGN.TOP_LEFT, 230, 78)

        # Creates a label for the traffic data display settings (settings related to how traffic data is displayed can be placed below).
        self.traffic_settings_label = lv.label(self.tile3)
        self.traffic_settings_label.set_text("Traffic data display")
        self.traffic_settings_label.align(lv.ALIGN.TOP_LEFT, 50, 100) # Positions the section label below the Settings title.


        # -----------------------------------------------
        # Stop selection - FR7
        # -----------------------------------------------
        # Creates a label for the stop selection.
        self.stop_label = lv.label(self.tile3)
        self.stop_label.set_text("Select stop")
        self.stop_label.align(lv.ALIGN.TOP_LEFT, 50, 220)  # Positions the stop selection label on the settings screen.

        # Creates a dropdown menu for selecting a stop.
        self.stop_dropdown = lv.dropdown(self.tile3)    
        self.stop_dropdown.set_options("")
  
        self.stop_dropdown.set_width(250)  # Sets the width of the stop dropdown menu.
        self.stop_dropdown.align(lv.ALIGN.TOP_LEFT, 250, 210)  # Positions the stop dropdown next to the "Select stop" label.

        # Runs when the selected stop changes
        self.stop_dropdown.add_event_cb(
            self.on_stop_changed,
            lv.EVENT.VALUE_CHANGED,
            None
            ) 

        """US3.3: Enable Transportation Type Selection"""
        # Creates a label describing the transportation type dropdown.
        self.transport_label = lv.label(self.tile3)
        self.transport_label.set_text("Transport type")
        self.transport_label.align(lv.ALIGN.TOP_LEFT, 50, 150) # Positions the label on the settings screen.

        # Dropdown menu implementation
        self.transport_dropdown = lv.dropdown(self.tile3) # Creates a dropdown menu on the settings screen.
        self.transport_dropdown.set_options("Bus\nTrain\nFerry\nAll") # Adds the four transportation types required by FR8.
        transport_options = ["Bus", "Train", "Ferry", "All"]

        if self.transport_type in transport_options:
            self.transport_dropdown.set_selected(transport_options.index(self.transport_type)) # Selects the previously saved transportation type instead of always selecting "All"
        else:
            self.transport_dropdown.set_selected(3) # Selects "All" as the default option (dropdown indexes start at 0).

        self.transport_dropdown.set_width(200) # Sets the width of the dropdown menu.
        self.transport_dropdown.align(lv.ALIGN.TOP_LEFT, 250, 140) # Positions the dropdown next to the "Transport type" label.
        self.transport_dropdown.add_event_cb(self.on_transport_changed,lv.EVENT.VALUE_CHANGED, None) # Calls on_transport_changed() whenever the user selects a different transportation type.


        # FR9: Save settings button
        self.save_button = lv.button(self.tile3)
        self.save_button.set_size(200, 45)
        self.save_button.align(lv.ALIGN.TOP_MID, -150, 300)
        # Create text inside the save button
        self.save_button_label = lv.label(self.save_button)
        self.save_button_label.set_text("Save as default")
        self.save_button_label.center()

        self.save_button.add_event_cb(self.save_settings, lv.EVENT.CLICKED, None) # Calls save_settings() when user clicks the button
        self.save_status_label = lv.label(self.tile3) # Creates label to display confirmation message
        self.save_status_label.set_text("")
        self.save_status_label.align(lv.ALIGN.TOP_MID, 0, 390)

        #FR10 Reset settings button
        self.reset_button = lv.button(self.tile3)
        self.reset_button.set_size(200, 45)
        self.reset_button.align(lv.ALIGN.TOP_MID, 150, 300)
        # Creates the text inside the reset button
        self.reset_button_label = lv.label(self.reset_button)
        self.reset_button_label.set_text("Reset to default")
        self.reset_button_label.center()
        #Calls reset_settings() when the button is clicked
        self.reset_button.add_event_cb(self.reset_settings, lv.EVENT.CLICKED, None)

        """US4.3: check Wi-Fi and update elapsed-time text every 2 seconds."""
        self.status_timer = lv.timer_create(self.on_status_timer, STATUS_CHECK_INTERVAL_MS, None)
        self.update_connection_status()

        """US5.1 - Journey selection screen"""
        self.journey_title = lv.label(self.tile4)
        self.journey_title.set_text("Journey selection")
        self.journey_title.set_style_text_font(lv.font_montserrat_28, 0) #Creates title with specific font for the journey selection screen
        self.journey_title.align(lv.ALIGN.TOP_MID, 0, 30)
        #Creates a label for starting point
        self.journey_from_label = lv.label(self.tile4) 
        self.journey_from_label.set_text("From")
        self.journey_from_label.align(lv.ALIGN.TOP_LEFT, 50, 130)
        #Creates a dropdown for choosing the starting point
        self.journey_from_dropdown = lv.dropdown(self.tile4)
        self.journey_from_dropdown.set_options("")
        self.journey_from_dropdown.set_width(250)
        self.journey_from_dropdown.align(lv.ALIGN.TOP_LEFT, 230, 120)
        # Creates a label for the destination.
        self.journey_to_label = lv.label(self.tile4)
        self.journey_to_label.set_text("To")
        self.journey_to_label.align(lv.ALIGN.TOP_LEFT, 50, 200)
        # Creates a dropdown for choosing the destination.
        self.journey_to_dropdown = lv.dropdown(self.tile4)
        self.journey_to_dropdown.set_options("")
        self.journey_to_dropdown.set_width(250)
        self.journey_to_dropdown.align(lv.ALIGN.TOP_LEFT, 230, 190)
         # Displays instructions for the user.
        self.journey_info_label = lv.label(self.tile4)
        self.journey_info_label.set_text("Select your starting point and destination")
        self.journey_info_label.align(lv.ALIGN.TOP_MID, 0, 300)

        """US5.2: Journey selection screen with starting stop and final destination stop"""
        self.journey_selection_label = lv.label(self.tile4) # Creates a label to diplay the selected starting stop and final destination stop 
        self.journey_selection_label.set_width(500)
        self.journey_selection_label.align(lv.ALIGN.TOP_MID, 0, 345)

        self.journey_from_dropdown.add_event_cb(self.on_journey_changed, lv.EVENT.VALUE_CHANGED, None) # Calls on journey_changed() when the user selectes a different starting point
        self.journey_to_dropdown.add_event_cb(self.on_journey_changed, lv.EVENT.VALUE_CHANGED, None) # Calls on_journey_stop_changed() when the user selectes a different final destination

        self.on_journey_changed(None) # Updates the journey selection label with the initial starting point and final destination stop 

    def on_journey_changed(self, _event): # Updates the journey selection label when the user selects a different starting point 
        stops = self.stop_names
        if len(stops) < 2:
            self.journey_selection_label.set_text("Stops are unavailable")
            return

        self.journey_from_stop = stops[self.journey_from_dropdown.get_selected()]
        self.journey_to_stop = stops[self.journey_to_dropdown.get_selected()]

        if self.journey_from_stop == self.journey_to_stop: # Checks if the selected starting stop and final destination stop are the same
            self.journey_selection_label.set_text("Choose different starting stop and final destination stop")
        else: 
            self.journey_selection_label.set_text("From: %s\nto: %s" % (self.journey_from_stop, self.journey_to_stop))


    """US4.2B - Manual refresh via the existing Trafiklab pipeline."""
    def on_manual_refresh(self, _event):
        #Request fresh departure data when the Refresh button is pressed.
        log("Manual departure refresh requested")
        self.update_departure_screen()

    """US4.3 - Show real connectivity and the result of the latest fetch."""
    def on_status_timer(self, _timer):
        """Refresh status labels without making an additional API request."""
        self.update_connection_status()


    """US4.3 - Show real Wi-Fi connectivity and live data status"""
    def update_connection_status(self):
        #Show actual Wi-Fi state and most recent Trafiklab request state.

        connected = network.WLAN(network.STA_IF).isconnected()

        self.wifi_status_label.set_text("Wi-Fi: Connected" if connected else "Wi-Fi: Disconnected")

        if not connected:
            data_text = "Live data: Offline (no Wi-Fi)"

        elif (self.live_data_status in (
                "Realtime available",
                "Scheduled only",
                "No departures")
            and self.last_data_update_ms is not None):
            # Calculate time since the latest successful request
            elapsed_ms = time.ticks_diff(time.ticks_ms(), self.last_data_update_ms)

            seconds_ago = max(0, elapsed_ms // 1000)

            data_text = "Live data: %s (%ds ago)" % (self.live_data_status,seconds_ago)

        else:
            data_text = "Live data: " + self.live_data_status

        self.live_data_status_label.set_text(data_text)



    
    """US1.2B: Departure screen displaying live public transport departure data""" 
    #API and departure handling functions
    @staticmethod
    def fetch_json(url): # Fetches JSON data from the specified URL and returns it as a Python dictionary 
        response = None
        try:
            response = urequests.get(url)
            if response.status_code != 200:
                raise RuntimeError("Trafiklab HTTP %s" % response.status_code)
            return response.json()
        finally:
            if response is not None:
                response.close()

    def load_stop_names(self):
        try:
            response = self.fetch_json(
                API_BASE + "/stops/name/Karlskrona/?key=" + TRAFIKLAB_API_KEY   #Fetches available stop in Karlskrona from Trafiklab 
            ) 
            for stop in response.get("stop_groups", []):
                name = stop.get("name")
                stop_id = stop.get("id")
                if name and stop_id and name not in self.stop_names:
                    self.stop_names.append(name)
                    self.stop_ids[name] = str(stop_id)
                if len(self.stop_names) == 15:    #Limits the dropdown to 15 stops 
                    break 

            if not self.stop_names:
                raise ValueError("Trafiklab returned no stops")

            #Restore saved stop or use the first available stop
            self.selected_stop = (
                self.saved_stop if self.saved_stop in self.stop_names
                else self.stop_names[0]
            )
            options = "\n".join(self.stop_names)
            self.stop_dropdown.set_options(options)
            self.stop_dropdown.set_selected(self.stop_names.index(self.selected_stop))
            self.journey_from_dropdown.set_options(options)
            self.journey_from_dropdown.set_selected(0)
            self.journey_to_dropdown.set_options(options)
            self.journey_to_dropdown.set_selected(
                1 if len(self.stop_names) > 1 else 0
            )
            self.on_journey_changed(None)
        except Exception as error:
            self.stop_names = []      
            self.stop_ids = {}
            self.selected_stop = ""
            log("Stop lookup error: %r" % (error,))
            self.departure_stop_label.set_text("Stop unavailable")
            self.departure_info_label.set_text(
                "Trafiklab ERROR: %s" % str(error)[:50]
            )

    def get_stop_id(self):
        if not self.selected_stop:
            raise ValueError("No stop selected")
        stop_id = self.stop_ids.get(self.selected_stop)
        if not stop_id:
            raise ValueError("Stop not found: " + self.selected_stop)
        return stop_id


    def get_departures(self): # Fetches departure data for the currently selected stop and transportation type from the Trafiklab API and returns it as a list of departures 
        if not network.WLAN(network.STA_IF).isconnected():
            raise RuntimeError("Wi-Fi is disconnected")
        stop_id = self.get_stop_id()
        url = API_BASE + "/departures/" + stop_id + "?key=" + TRAFIKLAB_API_KEY
        return self.fetch_json(url).get("departures", [])

    #Departure formating and display functions 
    @staticmethod
    def format_status(dep): # Formats the status of a departure based on its properties and returns a string represenation of the status 
        if dep.get("canceled", False):
            return "Cancelled"
        if not dep.get("is_realtime", False):
            return "Scheduled"
        delay = dep.get("delay") or 0
        if delay >= 60:
            return "Delayed %dm" % (delay // 60)
        if delay <= -60:
            return "Early %dm" % ((-delay) // 60)
        return "On time"

    

    def update_departure_screen(self):
        # Updates departure screen with the latest departure data
        self.departure_info_label.set_text("Loading departures...")

        """US4.3: Update status when a new API request starts"""
        self.live_data_status = "Loading..."
        self.update_connection_status()

        self.departure_stop_label.set_text(
            self.selected_stop + " | " + self.transport_type)

        # Clear old departure information
        for row in self.departure_rows:
            for column in ("time", "line", "destination", "status"):
                row[column].set_text("")
            row["status_text"] = ""

        try:
            departures = self.get_departures()
            mode = TRANSPORT_MODES[self.transport_type]
            shown = 0

            # US4.3: Track whether displayed departures contain realtime data
            has_realtime = False

            for dep in departures:
                route = dep.get("route") or {}

                if mode and route.get("transport_mode") != mode:
                    continue

                if shown >= len(self.departure_rows):
                    break

                timestamp = (dep.get("realtime") or dep.get("scheduled") or "")

                hhmm = (timestamp[11:16]
                    if len(timestamp) >= 16
                    else "--:--")

                line = str(route.get("designation") or route.get("name") or "-")

                destination = route.get("direction")

                if not destination:
                    destination = ((route.get("destination") or {}).get("name") or "-")

                status = self.format_status(dep)

                # Display data in the correct row
                row = self.departure_rows[shown]
                row["time"].set_text(hhmm)
                row["line"].set_text(line[:6])
                row["destination"].set_text(str(destination)[:20])
                row["status"].set_text(status)
                row["status_text"] = status

                # US4.3: Check actual realtime flag from Trafiklab
                if dep.get("is_realtime", False):
                    has_realtime = True

                shown += 1

            # US4.3: Save timestamp after successful API retrieval
            self.last_data_update_ms = time.ticks_ms()

            if shown == 0:
                # US4.3: No matching departures were found
                self.live_data_status = "No departures"

                self.departure_info_label.set_text("No departures for selected stop/type.")

            else:
                # US4.3: Determine status from actual API data
                self.live_data_status = ("Realtime available"
                    if has_realtime
                    else "Scheduled only")

                self.departure_info_label.set_text("Live data: Trafiklab.se")

        except Exception as error:
            # US4.3: Record failed API requests
            self.live_data_status = "Request failed"

            log("Departure loading error: %r" % (error,))

            self.departure_info_label.set_text("Trafiklab ERROR: %s" % str(error)[:50])

        # US4.3: Update Settings screen after API request
        self.update_connection_status()

        # Update colors for light/dark theme
        self.style_departure_screen()



    # -----------------------------------------------
    # FR3 - Automatic update of live departure data
    # -----------------------------------------------
    def auto_update_departures(self, timer):
        #skip update if no stop is selected 
        if not self.selected_stop:
            return
        self.update_departure_screen()
        self.last_departure_update = time.ticks_ms()  #store the time on latest update 


    def show_selection_pending(self):
        self.departure_stop_label.set_text(
            self.selected_stop + "|" + self.transport_type
        )

        # Clear old departures to avoid displaying incorrect data
        for row in self.departure_rows:
            for column in ("time", "line", "destination", "status"):
                row[column].set_text("")

            row["status_text"] = ""

        self.departure_info_label.set_text("Press refresh to load departures")

        # US4.3: Indicate that new selection has not been fetched yet
        self.live_data_status = "Waiting for refresh"
        self.last_data_update_ms = None
        self.update_connection_status()


    """ US3.2 Handeles stop selection"""  
    def on_stop_changed(self, event):

        stops = self.stop_names # Get all available stops
        index = self.stop_dropdown.get_selected() # Gets selected index
        if index >= len(stops): # Checks if index is valid
            return

        selected = stops[index] # Get selected stop
        if selected == self.selected_stop: 
            return # If there is no change in the selected stop, the function returns without any updates
        

        self.selected_stop = selected # Save the selected stop
        log("Selected stop: " + selected)
        self.update_departure_screen()

    """US1.3 Handle transport type selection"""
    def on_transport_changed(self, event):
        transports = ["Bus","Train", "Ferry", "All"]
        index = self.transport_dropdown.get_selected() # Gets selected index
        if index >= len(transports): # Checks that index is valid
            return 

        selected = transports[index] # Gets transport type

        if selected == self.transport_type: 
            return # If there is no change in the selected transportation type, the funcation returns without any updates

        self.transport_type = selected # Saves transport type
        log("Selected transport type: " + selected)
        self.show_selection_pending() # Update display without contacting Trafiklab 
    
    # FR9 - Save settings as default

    def save_settings(self, event):
        #Saves the selected settings to ESP32 flash memory.

        if not self.selected_stop:
            self.save_status_label.set_text("No stop selected")
            return

        settings = {
            "transport_type": self.transport_type,
            "selected_stop": self.selected_stop
        }

        try:
            # Saves the selected settings in a JSON file.
            with open("settings.json", "w") as file:
                json.dump(settings, file)

            log("Settings saved successfully")
            self.save_status_label.set_text("Settings saved!")

        except Exception as error:
            log("Error saving settings: %r" % (error,))
            self.save_status_label.set_text("Could not save settings")

    def load_settings(self):
        #Loads previously saved default settings.

        try:
            # Reads the saved settings from the JSON file.
            with open("settings.json", "r") as file:
                settings = json.load(file)

            valid_transports = ["Bus", "Train", "Ferry", "All"]
            saved_transport = settings.get("transport_type")
            saved_stop = settings.get("selected_stop")

            # Restores the saved transportation type.
            if saved_transport in valid_transports:
                self.transport_type = saved_transport

            if isinstance(saved_stop, str):
                self.saved_stop = saved_stop

            log("Default settings loaded successfully")

        except (OSError, ValueError, TypeError):
            log("No valid saved settings found. Using original defaults.")

        #FR10 Reset setitngs to stored Defaults
    def reset_settings(self, event):
        try:
            with open("settings.json", "r") as file:  # Opens json file containing saved default settings
                settings = json.load(file)
            valid_transports = ["Bus", "Train", "Ferry", "All"]
            saved_transport = settings.get("transport_type") #Reads previously saved default settings
            saved_stop = settings.get("selected_stop")
            if (saved_transport not in valid_transports or
                    saved_stop not in self.stop_names):
                raise ValueError("Invalid saved settings")
            self.transport_type = saved_transport #Restores the saved transportation type
            self.selected_stop = saved_stop #Restores the saved stop
            self.transport_dropdown.set_selected(valid_transports.index(self.transport_type)) #Updates the transportation type dropdown
            self.stop_dropdown.set_selected(self.stop_names.index(self.selected_stop))
            self.show_selection_pending()
            #Display confirmation message
            log("Settings reset to stored defaults")
            self.save_status_label.set_text("Settings reset!")
        except (OSError, ValueError, TypeError) as error:
            log("Could not reset settigs: %r" % (error,))
            self.save_status_label.set_text("No saved defaults found")
    
    @staticmethod
    def connect_wifi():
        'Function: Connects to WiFi'
        log("connecting to Wi-Fi SSID: " + WIFI_SSID)
        station = network.WLAN(network.STA_IF)
        station.active(True)
        station.connect(WIFI_SSID, WIFI_PASSWORD)
        started = time.ticks_ms()
        while (not station.isconnected() and
               time.ticks_diff(time.ticks_ms(), started) < 15_000):
            time.sleep_ms(250)
        log("Wi-Fi connected" if station.isconnected()
            else "Wi-Fi could not connect (timeout)")


try:
    app = Application()
except Exception as error:
    log("FATAL: %r" % (error,))
    sys.print_exception(error)
    raise

