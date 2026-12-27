# Video Frame Extractor

Extract still frames from video files directly in your browser. Video processing runs locally on your device.

## Live demo

[Open Video Frame Extractor](https://vf.toptstudio.xyz)

## Features

- Set the start and end times.
- Choose the extraction frame rate.
- Export frames as JPG or PNG.
- Preview frames before downloading.
- Download individual frames or all frames as a ZIP.
- Use the app on desktop or mobile.
- Choose from 57 interface languages.
- Continue using the app offline after its first successful load.

## How to use

1. Open the application and choose a video.
2. Set the start and end times, frame rate and output format.
3. Select **Extract Frames**.
4. Preview the results.
5. Download individual frames or the ZIP archive.

## Website files

- `index.html` — homepage and tool guide.
- `app.html` — frame extraction application.
- `privacy.html` — privacy and storage information.
- `assets/css/site.css` and `assets/js/site.js` — homepage and privacy page presentation.
- `assets/icons/vf-icon.svg` — canonical site and application icon.
- `assets/manifest/manifest.json` — install manifest used by the homepage and privacy page.
- `assets/js/sw.js` — complete offline service-worker implementation.
- `sw.js` — minimal root-level loader required by browser service-worker path restrictions; `app.html` alone registers it, with scope limited to `app.html`. The implementation and app-only cache are in `assets/js/sw.js`.
- `lang/` — application translations.
- `robots.txt`, `sitemap.txt`, `sitemap.xml` — search discovery files.

## Browser requirements

A modern browser with HTML5 video, Canvas and File API support.

## License

MIT. See [LICENSE](LICENSE).
