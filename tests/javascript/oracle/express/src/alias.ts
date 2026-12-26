import { Request, Response } from 'express';

interface MyRequest extends Request { tag?: string }
export function handle(req: MyRequest, res: Response) {
  res.json(req.body);
  return req.url;
}
