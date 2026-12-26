<?php
// php-map slice 3 fix round 7 (P42, C128): `self::` and a top-level const inside closures, arrow functions and anonymous classes, each measured first
class Reader {
  const IN = 'php://input';
  function direct() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents(self::IN);
  }
  function lazy() {
    return function () {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return file_get_contents(self::IN);
    };
  }
  function lazyStatic() {
    return static function () {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return fopen(self::IN, 'rb');
    };
  }
  function arrow() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fn() => file_get_contents(self::IN);
  }
  function staticArrow() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return static fn() => file_get_contents(self::IN);
  }
  function callback($a) {
    return array_map(function ($x) {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return file_get_contents(self::IN);
    }, $a);
  }
  function arrowInClosure() {
    return function () {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return fn() => file_get_contents(self::IN);
    };
  }
  function closureInArrow() {
    return fn() => function () {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return file_get_contents(self::IN);
    };
  }
  function arrowInArrow() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return fn() => fn() => file_get_contents(self::IN);
  }
}
const TOPK = 'php://input';
function topk() {
  return function () {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents(TOPK);
  };
}
function topkArrow() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fn() => file_get_contents(TOPK);
}
class Outer7 {
  const IN = 'php://input';
  function anonInClosure() {
    return function () {
      return new class {
        const IN = 'php://input';
        function g() {
          // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
          return file_get_contents(self::IN);
        }
      };
    };
  }
  function closureInAnon() {
    return new class {
      const IN = 'php://input';
      function g() {
        return function () {
          // ok: poi-php-source-http-request--stream-php_c_s_sinput
          return file_get_contents(self::IN);
        };
      }
    };
  }
}
function topAnonInClosure7() {
  return function () {
    return new class {
      const IN = 'php://input';
      function g() {
        // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
        return file_get_contents(self::IN);
      }
    };
  };
}
class SA { // fix round 8: a named function declared in a method has no class scope
  const IN = 'php://input';
  public function nestedNamed() {
    function sainner() {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return file_get_contents(self::IN);
    }
    return 1;
  }
  public function arrowInNamed() {
    function sainner2() {
      // ok: poi-php-source-http-request--stream-php_c_s_sinput
      return (fn() => file_get_contents(self::IN))();
    }
    return 1;
  }
  public function namedInClosure() {
    return function () {
      function sainner3() {
        // ok: poi-php-source-http-request--stream-php_c_s_sinput
        return file_get_contents(self::IN);
      }
    };
  }
  public function after() {
    // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
    return file_get_contents(self::IN);
  }
}
