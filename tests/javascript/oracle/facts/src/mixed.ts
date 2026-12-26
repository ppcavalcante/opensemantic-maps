import type { Ctx } from './b';
class Cmd {
  context!: Ctx;
  run() { this.context.stderr.write('x'); }
}
class Other {
  context!: { stderr: { write(s: string): void } };
  run() { this.context.stderr.write('y'); }
}
export { Cmd, Other };
