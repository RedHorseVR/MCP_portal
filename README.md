# mcp_portal

## Install

Install this project using its `setup` folder: run the setup script for your operating system: `setup\Win11_setup.bat` (Windows), `setup/Linux_setup.sh` (Linux) or `setup/MacOS_setup.command` (macOS). mcp_portal is built with Zygote (Zide): where Zygote is not installed yet, Setup says so and points to https://github.com/RedHorseVR (get it there, run its setup, which writes the variable `ZYGOTE_LOCATION`, then run this project's setup again). Setup sets the project up on this computer (the project icons and the shortcut), finds Zygote, says what is missing if it cannot, and opens this project. On a fresh clone the setup may need to run more than once, until the shortcut problem is fixed.

Version to install: M_0.0.12

mcp_portal is … (this line is yours to fill in: say what the project does and how to run it; Project settings > Project description writes it for you).

## For humans

mcp_portal is built under Zygote. Zygote (Zide) is a Python/Qt desktop window for building software together with AI chatbots. A project lives in one folder that the window shows as a workbench: it runs the program, keeps the Git history, and passes ZIPs and handoffs between you and the chatbots.

How it is built: `START_HERE.md` is the map, the doctrine is in `app_tree/notes/DOCTRINE.md`, the source is in `app/`. How you work: open the folder in Zygote, press Run to start the program, and keep what you want to do next in `app_tree/notes/OPEN_PINS.md`.

## For AIs

Read `START_HERE.md` first. It says how mcp_portal is built and what to do next, and it names the files that show how it works: the doctrine in `app_tree/notes/DOCTRINE.md`, the source in `app/`, the open pins in `app_tree/notes/OPEN_PINS.md`. Read them so you can help build it. How you work: follow the doctrine, log what is asked in the open pins, and build only when told to.
