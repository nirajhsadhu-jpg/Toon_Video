# America Hindi Cartoon Short (Free Codespaces Project)

Creates an original 30-second, vertical Hindi cartoon Short inspired by the **general visual language** in your reference screenshots:
- expressive stick-figure characters
- bold black outlines and bright flat colours
- comic speech bubbles and a yellow headline strip
- quick scene changes and a playful mini-story

It does **not** copy the reference creator's exact characters, artwork, dialogue, or story.

## Run in GitHub Codespaces

Open the project in a Codespace, then in the terminal:

```bash
chmod +x setup.sh run.sh
./setup.sh
python app.py
```

The finished MP4 will be saved as `output/america_hindi_short.mp4`.

## What it uses
- Python + Pillow for original vector-style cartoon frames
- Edge TTS Hindi voice (free to use without an API key; requires internet)
- FFmpeg for MP4 encoding and audio mixing
- Noto fonts for Hindi text

No paid API or GPU is required. Voice generation needs an internet connection. If the voice service is unavailable, the program still creates the video with generated background music and on-screen Hindi text.

## Change the story
Edit `SCRIPT_SCENES` near the top of `app.py`. Keep six scenes of about five seconds each for a 30-second Short.

## Output
- 720 × 1280 render (vertical 9:16)
- 24 FPS
- 30 seconds
- MP4 / H.264
