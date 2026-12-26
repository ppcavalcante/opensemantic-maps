// express-map slice 3, E20: a call chained on a claimed response (C30, C33)
import express, { Response, Router } from 'express';
const app = express();
app.get('/', (req, res) => res.status(200).json(1));
function t(res: Response) { res.status(200).json(2); }
function u(res: Response & { log: string }) { res.status(201).json(3); }
function v(res: Response) { res.set('a', 'b').json(4); }
function w(res: Response) { res.status(200).send(5); }
function x(res: Response) { res.json(6).status(1); }
function y(res) { res.status(200).json(7); }
const r = express.Router();
r.use((err, req, res, next) => res.cookie('a', 'b').json(8));
app.route('/x').get((req, res) => { res.status(200).json(1); });
const m = (r: Router) => r.route('/z').post((req, res) => res.status(201).json(4));
