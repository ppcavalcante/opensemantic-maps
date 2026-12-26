<?php
// php-map P44 (C36): a receiver fact's name is ASCII segments joined by ->, at most 8, `$this` only at the head; else fact-name-skipped
class N { public N $p; public PDO $pdo; }
class B { public C $c; }
class C { public PDO $c; }
class A { public B $b; }
class R {
  private PDO $db;
  public static PDO $x;
  function f(): void {
    $this->db->query('a');
    self::$x->query('b');
  }
}
function g(A $a, PDO $DB, N $n): void {
  $a->b->c->c->query('x');
  $DB->query('y');
  $n->p->p->p->p->p->p->pdo->query('z');
  $n->p->p->p->p->p->p->p->pdo->query('w');
}
