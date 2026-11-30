<?php
// PHP 5.5 built-in server exposes Content-Type as HTTP_CONTENT_TYPE on this host.
// Normalize CGI metadata only; keep production endpoint code unchanged.
if (!isset($_SERVER['CONTENT_TYPE']) && isset($_SERVER['HTTP_CONTENT_TYPE'])) {
    $_SERVER['CONTENT_TYPE'] = $_SERVER['HTTP_CONTENT_TYPE'];
}
if (!isset($_SERVER['CONTENT_LENGTH']) && isset($_SERVER['HTTP_CONTENT_LENGTH'])) {
    $_SERVER['CONTENT_LENGTH'] = $_SERVER['HTTP_CONTENT_LENGTH'];
}
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (substr($path, -4) === '.php') {
    $root = realpath(dirname(dirname(dirname(__FILE__))));
    $target = realpath($root . $path);
    if ($target && strpos($target, $root . DIRECTORY_SEPARATOR) === 0) {
        chdir(dirname($target));
        require $target;
        return true;
    }
}
return false;
