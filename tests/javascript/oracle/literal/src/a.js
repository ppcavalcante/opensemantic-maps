function f(name, d, base) {
  require('fs');
  require(`./a`);
  require(name);
  require(`${d}/a`);
  new URL('x', base);
}
