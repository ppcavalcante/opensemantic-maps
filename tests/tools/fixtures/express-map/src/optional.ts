// express-map slice 3, E22: an optional-chain read on a typed receiver (C31, probe-1 G6)
import express, { Request } from 'express';

function h(req: Request, other: express.Request) {
  const v = req?.headers;
  const w = other?.body;
  const x = req.body;
  const y = req?.headers?.host;
}
