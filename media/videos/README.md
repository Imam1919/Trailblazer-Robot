# Demo Videos

[← Back to README](../../README.md)

Click a video name to open it on GitHub, where you can play or download it. The GIFs are short previews.

| # | Video | Shows | Length |
|---|---|---|---|
| 1 | [01-manual-control.mp4](01-manual-control.mp4) | Driving the robot remotely from the dashboard in a car park | 0:42 |
| 2 | [02-object-following-qr.mp4](02-object-following-qr.mp4) | Screen recording from a phone (over AnyDesk): the QR Code Follower dashboard, live camera window and decision log while the robot follows the QR code | 2:12 |
| 3 | [03-obstacle-avoidance-1.mp4](03-obstacle-avoidance-1.mp4) | LiDAR obstacle avoidance while carrying a car tyre, run 1 | 0:34 |
| 4 | [04-obstacle-avoidance-2.mp4](04-obstacle-avoidance-2.mp4) | LiDAR obstacle avoidance while carrying a car tyre, run 2 | 0:26 |

## Previews

| Manual control | Object following (dashboard view) |
|---|---|
| ![Manual control](../../docs/images/demo-manual-control.gif) | ![Object following](../../docs/images/demo-object-following.gif) |

| Obstacle avoidance, run 1 | Obstacle avoidance, run 2 |
|---|---|
| ![Obstacle avoidance 1](../../docs/images/demo-obstacle-avoidance-1.gif) | ![Obstacle avoidance 2](../../docs/images/demo-obstacle-avoidance-2.gif) |

## In the object-following recording

- Top: **FOLLOWING MODE – ACTIVE** banner, the centre line (blue) and the 35% / 65% steering thresholds.
- Live log: one line per frame, e.g. `Pos:429.25 Size:189.00 | Steer:L Speed:4`. You can see the speed level go up as the QR code gets smaller (further away) and down as it gets bigger (closer), exactly as described in [docs/07](../../docs/07-qr-object-following.md#speed-how-big-is-the-qr).
- **Searching… (0.2s)** appears briefly whenever the QR code leaves the frame.

## Adding more videos

- Files must be under **100 MB** (GitHub's limit). Re-encode larger ones with:
  `ffmpeg -i in.mp4 -vf scale=-2:720 -c:v libx264 -crf 28 -preset veryfast -c:a aac -b:a 96k out.mp4`
- For a video that **plays inline** on a page: edit any `.md` file on github.com, drag the `.mp4` into the editor (under 10 MB on a free account), and commit.
