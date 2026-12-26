import { unlinkPromise } from './b';
async function mine(p: string) {}
export async function g(p: string) { await unlinkPromise(p); }
unlinkPromise = mine;
