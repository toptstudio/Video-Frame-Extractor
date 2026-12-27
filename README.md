# Video Frame Extractor

Extract still frames from video files directly in your browser. Video processing is performed locally.

## Live Demo

[Open Video Frame Extractor](https://vf.toptstudio.xyz)

[Source repository](https://github.com/toptstudio/Video-Frame-Extractor)

## Features

- Set the start and end times.
- Choose the extraction frame rate.
- Export frames as JPG or PNG.
- Preview frames before downloading.
- Download individual frames or all frames as a ZIP.
- Use the app on desktop or mobile.
- Choose from 57 interface languages.
- Continue using the app offline after its first successful load.

## How to Use

1. Open the app and add a video.
2. Set the start time, end time, frame rate and output format.
3. Select **Extract Frames**.
4. Preview the results.
5. Download individual frames or the ZIP archive.

## Website Files

- `index.html` — homepage and tool guide.
- `app.html` — frame extraction application.
- `privacy.html` — privacy and storage information.
- `site.css`, `site.js` — shared homepage/privacy styles and behavior.
- `lang/` — interface translations.
- `sw.js` — offline support.
- `manifest.json`, `icon.svg` — install metadata and application icon.
- `robots.txt`, `sitemap.txt`, `sitemap.xml` — search discovery files.

## Agent and Development Tools

Detailed agent instructions, verified project context, Playwright UI-audit tools, workflow-monitor scripts, tests and reusable GitHub Actions workflows are maintained in the shared [Topt Studio Agent Playbook](https://github.com/toptstudio/ToptStudio-Agent-Playbook). They are kept outside the website source so development tooling does not become part of the site's published files.

- [VF project context](https://github.com/toptstudio/ToptStudio-Agent-Playbook/blob/main/projects/video-frame-extractor/AI-CONTEXT.md)
- [Central audit and monitor tool guide](https://github.com/toptstudio/ToptStudio-Agent-Playbook/blob/main/tools/video-frame-extractor/README.md)

## Browser Requirements

A modern browser with HTML5 video, Canvas and File API support.

## License

MIT. See [LICENSE](LICENSE).

## Author

[Topt Studio](https://github.com/toptstudio)
