<?php
#[Attribute]
class A {}
#[A, Route("/x", methods: ["GET"])]
function f($c) { exec($c); }   // L5
