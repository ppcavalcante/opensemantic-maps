import type { Ctx } from './b';
class Other {
  context!: Ctx;
  run(x: string) {
    this.context.stderr.write(x);
  }
}
export { Other };
