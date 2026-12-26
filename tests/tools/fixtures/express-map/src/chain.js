// express-map slice 3, E20: a call chained on a claimed response (C30, C33)
import express, { Response } from 'express';
const app = express();
app.get('/', (req, res) => res.status(200).json(1));
// (typed: TypeScript only)
// (typed: TypeScript only)
// (typed: TypeScript only)
// (typed: TypeScript only)
// (typed: TypeScript only)
function y(res) { res.status(200).json(7); }
const r = express.Router();
r.use((err, req, res, next) => res.cookie('a', 'b').json(8));
app.route('/x').get((req, res) => { res.status(200).json(1); });
// (typed route receiver: TypeScript only)
