<?php
// php-map P24 (probe-2 §4, §6; slice-2 fix round 3): a catch type through a use alias
namespace App;
use PDOException as DbError;
// ruleid: poi-php-source-database--PDO-PDOException-errorInfo
function a() { try { x(); } catch (DbError $e) { return $e->errorInfo; } }
// ruleid: poi-php-source-database--PDO-PDOException-errorInfo
function b() { try { x(); } catch (DbError $e) { return $e->errorInfo; } finally { h(); } }
// ok: poi-php-source-database--PDO-PDOException-errorInfo
function c() { try { x(); } catch (Other $e) { return $e->errorInfo; } }
