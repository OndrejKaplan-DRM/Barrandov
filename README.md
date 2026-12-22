# Název aplikace

Jedna věta: co to je a pro koho.

## Spuštění

Otevři `dist/index.html` v prohlížeči, nebo `npm install && npm run build`.

## Build a testy

```text
npm run build     zdroj src/ → dist/ (esbuild, jeden příkaz)
npm test          dýmový test: start, první snímek, 0 chyb v konzoli
```

## Struktura

```text
src/        ručně psaný kód (moduly do ~600 řádků)
assets/     optimalizované assety (odvozené skriptem z originálů)
tools/      skripty: build, převody assetů, měření
test/       testy
docs/       architektura, rozhodnutí, měření, mapa (docs/MAP.md)
.std/       deník, výjimky, atestace (std.py)
```

## Autoři a licence

Viz `credits.json` a `LICENSE`. Vytvořeno s pomocí AI (Claude); podrobnosti v O aplikaci.
