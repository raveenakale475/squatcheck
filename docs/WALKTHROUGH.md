# 15-minute walkthrough

## Product (5 min) - for a gym or coaching business
- Problem to test, not assume: coaches cannot watch every set; lifters cannot see their own side view.
- Value: film a set on a phone, get the exact moment to look at and one thing to work on.
- Trust: says "cannot assess" instead of guessing, and shows the source of each rule.
- Questions to ask them: Who films? Is there room for a side view? Do coaches want to override findings?
  What would make a wrong result unacceptable?
- Objections: "It often says cannot assess" -> it is telling you the camera setup is wrong; show the recording tips.
  "We coach high-bar" -> the standard is a separate file; a second skill would be needed, plus validation.
  "Is this safe advice?" -> technique feedback only, not medical, coach stays in the loop.

## Demo (10 min)
1. Upload a clear side view. Show progress, rep cards, "show frame" jumps, source and uncertainty.
2. Upload a rear-angled clip: nothing is judged, and why.
3. Show a plate clip: circle and bar path, gaps where lost.
4. Change the depth band in `criteria.yaml`, upload again, show the verdict change.
5. Say what fails: missed reps when hidden, no bare-bar tracking.

## If a result looks wrong
1. Pause on the finding's frame: are the dots on the joints?  -> `pose.py`
2. Read "Uncertainty" and `jobs/<id>/result.json`: was a guard triggered? -> `analysis.measure`
3. Is the measurement right but the verdict odd? -> tolerance band in `criteria.yaml`
4. Is the wording wrong but the verdict right? -> `agent.py` / `SKILL.md`
