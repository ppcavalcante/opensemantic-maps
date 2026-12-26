import express, { Request } from 'express';

express.Router().get('/a', (req, res) => { req.body; });
const app = express();
app.get('/b', (req: Request, res) => { req.body; });
