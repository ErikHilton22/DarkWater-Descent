# Agent Prompting File (This feedback loop method has been discontinued)

This file will serve as the location where I build out the general description of this project. The coding agent will read through this file and its future edited versions before making any changes to the existing codebase.



## Goals

Create a 2D, 16-bit graphic style game where the user controls a scuba diver. The art style should resemble old style arcade games street fighter, sonic the hedgehog, and doom.

This is a horror game. The scuba diver should have limited visibility.

Player movement should be fluid, no ramp up or ramp down, just immediate start and stops.

Provide me with a short .md file that tells me how to run/open the project.

## Rules

The game should have a clean, layered 16-bit art style.

## Tools

C#

Godok 4.6

Python 

Use just these tools for now

## Structure/Modularity

The file architecture for this project should be very modular, with good, human-readable file names. There should be a gitignore file as well. 

## Diver Description

The diver which the user controls, should resemble a healthy, in-shape, human being. The legs should kick in the direction that the diver is moving. The diver should blow bubbles as it moves; it should also blow bubbles less frequently when not moving. The divers suit should be gray and the belt should be a calm yellow. The oxygen tank should be small and just slightly visible as it is attached to the diver's back. The diver should not be cartoonish, but rather look as if a human being was put into 16-bit form 

## Startup Sequence

The diver should jump down from a boat and quickly descend into the darker, deeper part of the ocean, and stop in front of an eerie entrance to a cave. The words "GO!" should display in the middle of the screen and then fade away. From here, the game is active.

## Features

### Player movement

The arrow keys or the AWSD keys should control movement. If the lfet or right keys are held down in unison with the up or down keys, the diver should swim diagonally in those directions.

### Stat Trackers

#### Oxygen Monitor

In the top left, there should be a circular guage that shows the diver's remaining oxygen. It should constantly be decreasing, and after every minute 20% of the oxygen should be gone. In the middle there should be a little sindow where you can see the exact amount of pressure is left in your tank. The units should be in PSI and start at 2500. Once the oxygen guage hits zero, the screen should fade to black and the game should end.

#### Altitude Tracker

A guage in the top right that displays the scuba divers depth, if the If the user ascends too fast, meaning they have held the up arrow or the W key down for more than 5 seconds, the guage should flash red to indicate a warning

#### Nitrogen Level meter

 At the top middle of the screen, there should be a nitrogen level meter. If the user ascends too fast, their nitrogen level should also increase. As long as the diver does not ascend too quickly too often, the nitrogen level meter should slowly decrease back to zero. IF the nitrogen gets maxed out due to repeated fast ascensions, the diver should flail its limbs around and die. The screen should fade to black and the game should end when this happens.