declare function requireModule(id: string): unknown;
export function load(name: string) {
  requireModule('lodash');
  return requireModule(name);
}
