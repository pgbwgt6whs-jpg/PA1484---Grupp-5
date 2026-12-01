
# PA1484 – Software Development: Public Transport Information and Interaction on ESP32

## Introduction
This project was developed by Group 5 as part of the PA1484 Software Development course.

Group members: Elsa, Sedra, Ayat, Mette & Emily

The project is a public transportation information system built using an ESP32 with a touchscreen. It allows users to view live departures in Karlskrona, select stops and transportation types, save default settings, and choose a starting point and destination for a journey.

The application uses the Trafiklab API to retrieve real-time departure information through Wi-Fi. The application also uses the ResRobot API to search for journeys between selected stops. It is developed using MicroPython, LVGL for the touchscreen interface, and PlatformIO with Visual Studio Code for the ESP32 development environment.
## Getting started

### Prerequisites
The following hardware and software are required:

- ESP32 microcontroller with a compatible touchscreen.
  
- Visual Studio Code with the PlatformIO extension.
  
- Git for cloning the repository.
  
- MicroPython and the required project libraries, including LVGL.
  
- Wi-Fi connection.
  
- Trafiklab API key to access live departure data.
  
- USB cable to connect the ESP32 to a computer.

- ResRobot API key for searching and displaying journey options.

- All API keys and Wi-Fi credentials must be stored locally in a separate file named "secrets.py". This should not be uploaded to GitHub.  
  
### Installation
1. Clone the project repository from GitHub and open it in Visual Studio Code.

2. Install the PlatformIO extension if it is not already installed.

3. Connect the ESP32 to the computer using a USB cable.

4. Set up the required firmware and dependencies according to the project's configuration.

5. Create a local secrets.py file containing "WIFI_SSID", "WIFI_PASSWORD", "TRAFIKLAB_API_KEY" and            "RESROBOT_API_KEY". Keep this file private. 

6. Make sure the project files are ready to be uploaded to the ESP32.
   
## Building and running
The application runs on an ESP32 microcontroller with a touchscreen. The project uses Visual Studio Code and PlatformIO for development and uploading the software.

**Building and Uploading**

1. Open the project in Visual Studio Code with PlatformIO installed.

2. Connect the ESP32 to the computer using a USB cable.

3. Configure the Wi-Fi credentials, Trafiklab API key and ResRobot API key in "secrets.py".

4. Open PlatformIO -> Project Tasks -> t4s3-micropython -> Custom.

5. Select Build Python application to build the MicroPython application.

6. Select Deploy complete project to deploy the project to the ESP32-S3.

7. Restart the ESP32 to launch the application.

8. To view debugging information open PlatformIO -> Project Tasks -> t4s3-micropython -> General -> Monitor 

**Starting the Application**

When the ESP32 starts, the application initializes the touchscreen, loads previously saved settings and attempts to connect to Wi-Fi. It then requests live departure information from the Trafiklab API.

An internet connection is required to retrieve live data.

**Using the Application**

Users navigate between the four screens by swiping horizontally on the touchscreen:

Starting screen: Displays project information and group members.

Departures screen: Shows live departure times, transport lines, destinations and departure status.

Settings screen: Allows users to select a stop and transportation type, save or reset default settings, and view connection status. Users can refresh the data manually. 

Journey selection screen: Allows users to choose a starting stop and destination.

The departure information is automatically refreshed every 60 seconds.

The application does not require command-line arguments. Users interact with it through the touchscreen.
## Features

- [x] US1.1: As a user, I want to see a starting screen displaying the project name, current program version, group number, and members names.
- [x] US1.2B: As a user, I want to see the departure screen showing departure data: departure time, line, destination, and departure status for any destinations in Karlskrona using live data from Trafiklab.
- [x] US2.1: As a user, I want to navigate between different screens by sliding a finger over the touchscreen.
- [x] US3.1: As a user, I want to access a settings screen.
- [x] US3.2B: As a user, I want to select different stops from US1.2B.
- [x] US3.3: As a user, I want to select a transport type (bus, train, ferry, and all) using a dropdown.
- [x] US3.4: As a user, I want to save my current settings as the default and have them restored when the device restarts.
- [x] US3.5: As a user, I want to reset my current settings to the stored default settings.
- [x] US4.1: As a user, I want the live departure data to update automatically in 60 seconds.
- [x] US4.2: As a user, I want to manually refresh the departure data.
- [x] US4.3: As a user, I want to see the current Wi-Fi connection and live data status on the settings screen.
- [x] US5.1: As a user, I want to access a journey selection screen.
- [x] US5.2: As a user, I want to select a starting stop and a final destination stop.
- [x] US5.3: As a user, I want to see the top 5 matching journeys that show the departure time for each intermediate stop where I must change transportation.
