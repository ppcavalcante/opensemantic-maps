// express-map slice 3, E17: parameters of a handler written inline in a route call on a claimed receiver
import express, { Router } from 'express';

const app = express();
express.Router().get('/', (req, res) => { req.body; });
const mount = (r: Router) => r.post('/', (req, res) => res.json(1));
app.route('/x').get((req, res) => {
  res.json(req.headers);
});
app.use((err, req, res, next) => { res.json(req.body); });
app.get('/y', async function (req, res, next) { next(req.body); });
app.param('id', (req, res, next, id) => { req.body; });
app.get('/z', (req) => req.body);
app.get('/w', h, (q, s) => s.json(q.headers));
app.use((req, res) => res.json(req.body));
function later(req, res) { res.json(req.body); }
express.Router().get((req, res) => { req.body; });
