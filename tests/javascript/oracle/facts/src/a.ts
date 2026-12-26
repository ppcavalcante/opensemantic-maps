import type { Ctx } from './b';
class Cmd {
  context!: Ctx;
  run() {
    this.context.stderr.write('x');
    this.context.stderr.write('y');
  }
}
const n = 'this.context.stderr';
export { Cmd, n };
