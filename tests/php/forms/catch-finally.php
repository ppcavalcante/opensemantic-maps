<?php
// php-map P24 (03 item 3, probe-1 §3; slice-2 adversarial B2): a catch parameter, with a finally clause, two catch clauses or a union catch
function load($db) {
    try {
        $db->run();
    } catch (\PDOException $e) {
        // ruleid: poi-php-propagator-copy--Core-Exception-getMessage
        error_log($e->getMessage());
    } finally {
        $db = null;
    }
}
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function b($db) { try { $db->run(); } catch (X $x) { g(); } catch (\PDOException $e) { f($e->getMessage()); } finally { h(); } }
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function c($db) { try { $db->run(); } catch (X | \PDOException $e) { f($e->getMessage()); } }
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function d($db) { try { $db->run(); } catch (X | \PDOException $e) { f($e->getMessage()); } finally { h(); } }
// ok: poi-php-propagator-copy--Core-Exception-getMessage
function e($db) { try { $db->run(); } catch (Thing $e) { f($e->getMessage()); } finally { h(); } }
// ok: poi-php-propagator-copy--Core-Exception-getMessage
function f2($db) { try { $db->run(); } catch (\PDOException $e) { g(); } finally { f($x->getMessage()); } }
// ruleid: poi-php-propagator-copy--Core-Exception-getMessage
function c2($db) { try { $db->run(); } catch (\PDOException $e) { f($e->getMessage()); } }
function n6($db) {
    try {
        $db->run();
    } catch (
        \App\NotFound
        | \PDOException $e
    ) {
        // ruleid: poi-php-propagator-copy--Core-Exception-getMessage
        f($e->getMessage());
    } finally {
        h();
    }
}
function n6c($db) {
    try {
        $db->run();
    } catch (\PDOException
             | \App\NotFound $e) {
        // ruleid: poi-php-propagator-copy--Core-Exception-getMessage
        f($e->getMessage());
    }
}
function r5() { try { x(); } catch (\PDOException $e) {} catch (\RuntimeException $e) { $e->errorInfo; } }
