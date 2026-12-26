// express-map slice 3, E18: route calls on an unannotated parameter are unclaimed (C33);
// no Express id gets a point by name in a file importing express (no import form)
import express from 'express';

function mount(r, app, res) {
  r.get('/', (req, res) => { req.body; });
  app.get('/x', function (req, res) { res.json(req.headers); });
  res.json(1);
}
// a maker's value through express-serve-static-core, which has no runtime export (security minor)
import e from 'express-serve-static-core';
const x = e(); x.get('/s1', (req, res) => { req.body; });
