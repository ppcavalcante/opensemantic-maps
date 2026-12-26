// express-map slice 3, E21: the module and maker forms (C35, C42)
import express, { Router } from 'express';
const cjs = require('express');

function setup(d, h) {
  const app = express();
  app.use(express.json());
  app.use(express.static(d));
  app.get('/', h);
  const r = Router();
  r.get('/x', h);
  express.Router().get('/y', h);
  cjs.json();
  cjs().get('/z', h);
}
// a named Router through express-serve-static-core: its own module spelling only (C37), no maker
import { Router as R2 } from 'express-serve-static-core';
R2().get('/s2', (req, res) => { req.body; });
