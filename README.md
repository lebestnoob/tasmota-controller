# Tasmota Controller
A very simple controller for Tasmota smart switches (WIP)

## Background

My smart switches are in a network inaccessible to the LAN. I could run homeassistant on the server, but on the resource constrained platform I run services on (1GB RAM), its operation came with frequent OOM crashes. Given that it was only necessary to run one automation, I felt that a Python script running on the server would be more suitable.

## Usage

There is no precompiled package available at the moment. This is currently a proof of concept. To run it, clone the repo, run `pip install -r requirements.txt` and `flask run` for the developer environment.

On the first start, it'll ask you to add a device. Follow its instructions. At the moment, it can query power statistics and its current state.

## Future Plans
* Connectivity checks & proper handling of network errors
* Weather integration (Partial)
* Energy Statistics (Unlikely)

## Notes

* This software has been written to target single switched power-metering capable outlets
* Enabling HTTP API is preferred, but optional
* Statistics are not tracked at the moment. Passwords are stored in plaintext in the database
* Tested with Tasmota 16.0.0

## Timers
* ~~Timers 1-16 need to be manually queried over the HTTP API~~ The implementation here is inefficient. I missed a command. It'll be updated at a later date
* HTTP API must be enabled
* The device must be properly configured with the local time zone
* The timer functionality must be enabled beforehand. 