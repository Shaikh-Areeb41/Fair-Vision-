# FairVision web

The React workspace. It reads everything from the API; nothing on screen is made up in the browser.

    npm install
    npm run dev      # expects `uv run fairvision serve` on port 8000
    npm test         # group counts
    npm run build    # type-check, then build to dist/
    npm run e2e      # browser and accessibility tests, against the Docker stack on port 8080

`openapi.json` is the API description. After changing the API, save the new one over it and run `npm run types`; a Python test fails if it is out of date.

The Urdu text in `src/i18n.ts` was written by an AI and needs review by a native speaker.
