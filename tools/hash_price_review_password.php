<?php

if (PHP_SAPI !== 'cli') {
    exit(1);
}
$password = trim(file_get_contents('php://stdin'));
if (strlen($password) < 20) {
    exit(1);
}
echo password_hash($password, PASSWORD_BCRYPT);
