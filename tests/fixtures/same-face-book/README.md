# Same-face fixture

A synthetic book for the faces-and-hands gates (v0.12.0, `tests/test_faces_hands.py`).
Everything is invented: the images are 4x4 placeholder PNGs, the characters are "Papa"
and "Kid", the sessions are made-up strings. No photos and no real people.

`library/same-face-book` passes the v0.11.0 audit (apart from the missing text
approval) and fails `audit_project.py --release` on v0.12.0 for four reasons:

- `faces`: Papa's observed face (one raised brow, sideways gaze, pursed "o") is the
  same in all five reviewed scenes, although every spec gives him another emotion;
- `review: S02`: the record was written by the generating session;
- `review: S04`: Kid's pushing hands are a mirrored copy with unclear left and right,
  although the reviewer marked them `pass`;
- `review: S06`: the selected image has no review record.

`studio/comments.json` has two owner comments about the same face on different
dates, for the retrospective's `recurring_complaint` signal. The tests copy the book
to a temporary folder and change it there (the control variant passes the review and
emotion gates).
