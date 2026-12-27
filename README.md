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
- Reopen the cached app page after a successful service-worker install; complete offline operation is not guaranteed because supporting resources are outside the worker's app-only scope.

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
- `assets/icons/icon.svg` — canonical vector brand icon.
- `assets/icons/favicon.ico`, `favicon-16x16.png` and `favicon-32x32.png` — browser favicons.
- `assets/icons/apple-touch-icon.png` — 180×180 Apple touch icon.
- `assets/icons/icon-192.png`, `icon-512.png` and `icon-maskable-512.png` — PWA installation icons.
- `assets/manifest/manifest.json` — install manifest used by the homepage and privacy page.
- `sw.js` — complete app-only offline service worker. `app.html` alone registers it with scope limited to `app.html`.
- `lang/` — application translations.
- `robots.txt`, `sitemap.txt`, `sitemap.xml` — search discovery files.

## Browser requirements

A modern browser with HTML5 video, Canvas and File API support.

## License

MIT. See [LICENSE](LICENSE).
