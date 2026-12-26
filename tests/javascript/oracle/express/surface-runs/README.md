Canned `jsmap.js surface --express N` runs for build/surface_express.py's tests
(express-map slice 2, E14, E15, E15b, E15c), written by hand: `4.txt` and `5.txt`
stand for the two majors' runs, `base.txt` for the Node surface (its
`# node-runtime:` header is what the merged surface copies), `supplement.txt` for
`coverage/express-4x-supplement.txt` with the pinned `lib/express.js` sha256.
Between the runs: `express.query` and `express.Request.param` are 4.x only,
`express.ParamsFlatDictionary` 5.x only, `express.Application.router` gains
`type=`/`callable` in 5.x and `express.Request.host` is deprecated in 4.x only.
