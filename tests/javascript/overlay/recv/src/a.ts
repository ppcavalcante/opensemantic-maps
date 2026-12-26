import type { Ctx } from './b';
class Cmd {
  context!: Ctx;
  run(x: string) {
    this.context.stderr.write(x);
    this.context.stdout.write(x);
    this.context?.stderr.write(x);
  }
}
export { Cmd };
