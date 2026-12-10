# Painter/Critic agents with Google ADK

Two agents draw a picture together on a 200x200 canvas. The Painter draws with drawing tools and the Critic looks at the saved image and gives feedback. The rounds run in an ADK LoopAgent until the Critic stops them or 30 rounds are done. The model is Gemma 4 31B and Lehmus needs the University of Oulu VPN.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.11 or newer is needed. Copy `.env.example` to `.env` and fill in the API keys. `MODEL_PROVIDER=bedrock` uses the course's backup endpoint and works without the VPN.

## Run

```bash
python check_model.py
python main.py
```

`check_model.py` checks that the model works with tools and images. The round images and the conversation log are saved in the output folder.

## Subject

A Finnish summer cottage by a lake at sunset: a red wooden cabin with white window frames and a dark gray roof standing on a green shore, two tall dark green spruce trees next to the cabin, a calm blue lake in the lower part of the picture with a small wooden jetty, an orange and pink sunset sky, and a low orange sun in open sky on the right side of the picture, not hidden by the cabin or the trees, with its reflection on the water below it.

## Design

The system uses the generator-critic pattern with a LoopAgent because every round is the same two steps. The Painter draws, the Critic reviews and ends the loop with exit_loop when the drawing is good enough. The Critic sees the drawing before and after each round. If a round made the drawing clearly worse it calls reject_changes and the canvas goes back to how it was before the round. The Critic's review goes to the Painter through the session state. Both agents get the canvas as an image before every model call and the Painter's copy has a coordinate grid so it can see where to draw.

The Painter has five tools: fill_background, draw_rectangle, draw_ellipse, draw_polygon and draw_line. Each call draws a whole shape so every round shows visible progress and together they cover everything a simple scene needs.

The canvas has a back layer for the sky, ground and water and a front layer for the cabin, trees and jetty. In the first tests the Critic asked for a sky band that covered the cabin. With the layers a change to the background can no longer cover the objects. The color "erase" clears an area of the front layer so objects can be moved.
