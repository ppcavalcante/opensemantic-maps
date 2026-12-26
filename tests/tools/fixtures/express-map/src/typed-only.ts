// express-map slice 3, E19: a type-only import of each module (C37)
import type { Request, Response } from 'express';
import { NextFunction, Response as CoreResponse } from 'express-serve-static-core';

export const h = (req: Request, res: Response, next: NextFunction) => {
  res.json(req.body);
};
export function g(res: CoreResponse) {
  res.json(1);
}
