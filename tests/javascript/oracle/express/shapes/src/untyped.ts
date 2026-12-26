import express from 'express';

export function mount(r = express.Router()) {
  r.post('/c', (req, res) => { req.body; });
}
