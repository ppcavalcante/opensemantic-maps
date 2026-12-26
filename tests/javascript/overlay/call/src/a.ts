import { unlinkPromise } from './b';
export async function f(p: string) { await unlinkPromise(p); }
