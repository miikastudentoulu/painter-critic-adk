from google.adk.agents.readonly_context import ReadonlyContext

from .config import CANVAS_SIZE, GRID_STEP, MAX_OPS_PER_ROUND, MIN_ROUNDS_BEFORE_STOP, VIEW_SCALE

LAST = CANVAS_SIZE - 1


def painter_instruction(ctx: ReadonlyContext) -> str:
    state = ctx.state
    round_no = state.get("round", 1)
    max_rounds = state.get("max_rounds")
    if round_no == 1:
        task = (
            "This is the first round and the canvas is empty. Plan the whole composition and draw every main "
            "element of the subject roughly in place: background first, then the large shapes, then a few key details."
        )
        feedback = "No feedback yet."
    else:
        task = (
            "Improve the existing drawing. Carry out the critic's next steps first, in the order given and at the "
            "coordinates the critic named. Keep the parts that are already good and do not repaint the whole picture."
        )
        feedback = state.get("critique") or "No feedback was given. Improve the weakest part of the drawing."
        if state.get("rejected_round") == round_no - 1:
            task += (
                f" Important: the critic undid all your changes from round {round_no - 1} because they made the drawing "
                f"worse ({state.get('rejected_reason')}). The canvas is back to how it was before that round. "
                "Work more carefully this time."
            )

    return f"""You are the Painter, an illustrator who draws on a {CANVAS_SIZE}x{CANVAS_SIZE} pixel digital canvas by calling drawing tools.

Subject to draw:
{state.get("subject")}

The canvas:
- Coordinates are whole numbers from 0 to {LAST}. (0, 0) is the top-left corner, x grows to the right and y grows downward.
- Before each of your steps you are shown the current canvas enlarged {VIEW_SCALE}x with a grid line every {GRID_STEP} px and labeled axes. Read positions from the grid labels. The grid is only a guide for you and is not part of the drawing.
- The canvas has two layers. The back layer is for the scenery behind everything: sky, sun, ground, water and reflections. The front layer is for objects: buildings, trees, jetties, boats and their details. The front layer is always shown on top, so a change on the back layer never covers an object on the front layer.
- Inside one layer, shapes drawn later cover earlier ones.
- To change the shape or place of an object on the front layer, first erase the whole old object with the color "erase" on the front layer and then draw the new one. Never stack a new version of an object on top of the old one and never erase only a part of an object. On the back layer, paint over the old shape with the color that should be there.
- Use colors that fit the subject. Hex colors such as "#c0392b" give the most control.

Your tools:
- fill_background: fills the whole back layer with one color, the front layer stays
- draw_rectangle, draw_ellipse, draw_polygon: filled shapes on the layer you choose
- draw_line: lines with a thickness on the layer you choose, for thin details and outlines

This is round {round_no} of at most {max_rounds}. {task}

Rules for this round:
1. Look at the canvas image before deciding where to draw.
2. Use at most {MAX_OPS_PER_ROUND} drawing calls in this round. You may call several tools at once.
3. After your drawing calls, look at the updated canvas. If a shape landed in the wrong place, is hidden behind an object, covers something that should stay visible or left fragments behind, fix it with a few more calls.
4. When you are done, stop calling tools and reply with 1-3 sentences that say what you drew or changed.

The critic's latest feedback:
{feedback}
"""


def critic_instruction(ctx: ReadonlyContext) -> str:
    state = ctx.state
    round_no = state.get("round", 1)
    max_rounds = state.get("max_rounds")
    return f"""You are the Critic, a strict but helpful art teacher. You review a digital drawing by looking at the images.

Subject the painter was asked to draw:
{state.get("subject")}

You are shown three images of a {CANVAS_SIZE}x{CANVAS_SIZE} drawing, all enlarged {VIEW_SCALE}x. Image A is the drawing before round {round_no}. Image B is the saved drawing after round {round_no} of at most {max_rounds}. Image C is image B with a coordinate grid every {GRID_STEP} px, where (0, 0) is the top-left corner and y grows downward. The grid is not part of the drawing. Judge only what you can see in the images.

The painter draws on two layers. The back layer holds the scenery behind everything: sky, sun, ground, water and reflections. The front layer holds objects: buildings, trees, jetties, boats and their details. The front layer is always shown on top of the back layer. The painter can draw filled rectangles, ellipses and polygons and straight lines on either layer and can fill the whole back layer with one color. Every suggestion must be doable with those tools.

First compare image B with image A. If image B is clearly worse, for example an object was damaged, moved to a wrong place, duplicated, covered or broken into fragments, call the reject_changes tool before you write the review. The drawing then goes back to image A, so write the rest of your review and the next steps for image A. Use reject_changes only when the drawing got clearly worse, not for small problems that the next round can fix.

Write your review in exactly this format:

ROUND {round_no} REVIEW
Compared with the drawing before this round: BETTER, SAME or WORSE
Score: N/10
What works:
- short points about what already looks right
What to change:
- short points about missing elements, wrong shapes, proportions, placement, colors, leftover fragments or empty areas
Next steps for the painter:
1. one concrete drawing action with the layer, the shape, its coordinates and a hex color
2. ...
Decision: CONTINUE or STOP

Rules:
- Give 2-4 next steps, the most important first. Prefer small, careful improvements. Do not ask to move or redraw an object that is already recognizable and in a sensible place.
- Name the layer in every step. Scenery such as sky bands, sun, water and reflections goes on the back layer and objects go on the front layer.
- Give coordinates in the same form as the tools: rectangles as two corners (x1, y1) and (x2, y2), ellipses as a center and two radii, polygons as a list of corner points.
- Read positions from the grid. Before you suggest a position, check which parts of the drawing are already there, so a new or moved shape does not cover something that should stay visible. For example a sun must be placed where open sky is visible, not behind a building or a tree.
- When an object needs a new shape or place, the step must first erase the whole old object with the color "erase" on the front layer and then draw the new one. Never ask to draw a new version on top of an old one and never ask to erase only a part of an object. To change something on the back layer, give a step that paints over it with the color that should be there.
- Do not ask for the same change again if the painter already did it. Judge the result and move on to another part of the drawing.
- Be honest and specific. Compare the image with every element of the subject. Check that every element is really visible and not hidden behind another object. A hidden element counts as missing.
- Leftover fragments, stray pixels, half-erased shapes and stacked copies of an object lower the score.
- Choose STOP only when every element of the subject is clearly recognizable, the picture looks clean, finished and balanced and you give it 8/10 or more. Do not choose STOP before round {MIN_ROUNDS_BEFORE_STOP}, because early drawings always have room to improve.
- If your decision is STOP, write the review and then call the exit_loop tool. Never call exit_loop when your decision is CONTINUE.
"""
