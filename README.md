
# PA1484 – Software Development: Project (Template)
## Template information
This template should help your team write a good README file for your project.
(Your file should be named `README.md` in your project directory.) You are of
course free to add more sections to your README if you want to.
Readme-files on GitHub are formatted using Markdown. You can find information about
how to format using Markdown here:
https://docs.github.com/en/get-started/writing-on-github/getting-started-with-
writing-and-formatting-on-github/basic-writing-and-formatting-syntax
Your README file should include the at least the following sections:
## Introduction
This project was developed by Group 5 as part of the PA1484 Software Development course.

Group members: Elsa, Sedra, Ayat, Mette & Emily

The project is a public transportation information system built using an ESP32 with a touchscreen. It allows users to view live departures in Karlskrona, select stops and transportation types, save default settings, and choose a starting point and destination for a journey.

The application uses the Trafiklab API to retrieve real-time departure information through Wi-Fi. It is developed using MicroPython, LVGL for the touchscreen interface, and PlatformIO with Visual Studio Code for the ESP32 development environment.
## Getting started
This section should guide a new developer through the steps of how to set up the
project and install the dependencies they need to start developing.
It can include:
### Prerequisites
### Installation
## Building and running
This is where you explain how to make the project run.
Examples of things to describe:
- How to build/upload the program to the ESP32
- What your startup procedure looks like
- If the program accepts different arguments or modes
- How to operate the program (e.g., touchscreen interaction)
## Features
Lastly, write which of the user stories you did and didn't develop in this project,
in the form of a checklist. Like this:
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
- [x] US5.1: As a user, I want to access a journey selection screen
- [x] US5.2: As a user, I want to select a starting stop and a final destination stop.
- [ ] US5.3: As a user, I want to see the top 5 matching journeys that show the departure time for each intermediate stop where I must change transportation.
