# Video Frame Extractor

Extract frames from video files in your browser. Videos are processed locally and are not uploaded.

## Live Demo

[Open Video Frame Extractor](https://toptstudio.github.io/Video-Frame-Extractor/)

[Source repository](https://github.com/toptstudio/Video-Frame-Extractor)

## Features

- Set the start and end times.
- Choose the extraction frame rate.
- Export frames as JPG or PNG.
- Preview frames before downloading.
- Download individual frames or all frames as a ZIP.
- Use the app on desktop or mobile.
- Select from 57 interface languages.
- Continue using the app offline after its first successful load.

## How to Use

1. Open the app and add a video.
2. Set the start time, end time, frame rate, and output format.
3. Select **Extract Frames**.
4. Preview the results.
5. Download individual frames or the ZIP archive.

## Run Locally

From the project directory, start a local server:

```bash
python -m http.server 8000
```

Open [http://localhost:8000](http://localhost:8000).

## Project Files

- `index.html` — application interface and logic
- `lang/` — translation files
- `sw.js` — offline support
- `manifest.json` — web app settings
- `icon.svg` — application icon
- `robots.txt` and `sitemap.xml` — search engine files
- `wrangler.jsonc` — Cloudflare Workers configuration

## Browser Requirements

A modern browser with HTML5 video, Canvas, and File API support.

## License

MIT. See [LICENSE](LICENSE).

## Author

[Topt Studio](https://github.com/toptstudio)
