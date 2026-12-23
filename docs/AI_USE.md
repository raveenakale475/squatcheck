# How AI was used

**Delegated:** an AI agent (Claude) wrote essentially all the code, the skill, the tests and these documents,
and found the test clips.

**Inspected by the agent:** annotated frames and tracker positions viewed as images; rep counts compared with
2 frames per second contact sheets; unit tests; one upload through the running web page.

**Inspected by me (candidate):** ______  (fill in honestly before submitting; you will be asked about the code)

## A meaningful failure, caught and corrected
The first full run reported **"9 checks met, 0 failed"** on one clip. Looking at the frames showed the
skeleton at the bottom was bunched on the weight plate and the "barbell" was a sign above a door. Every number
was plausible and wrong. Pose visibility scores did not reveal it.

Fixes: withhold measurements when limb lengths change implausibly from standing; reject frames where the
body leaves the picture; require the side view while standing; accept only plate-outline circles that move with
the lifter. That clip now reports "cannot assess" throughout.

Also abandoned: tracking a bare bar end. Template matching, optical flow and torso-rotated templates all
drifted, and one drifted path produced a false "meets" for bar over mid-foot.
