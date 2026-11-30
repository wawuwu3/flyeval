<?php

// Server-side AI provider settings. Direct HTTP requests execute this file and return no content.
return array(
    "DEEPSEEK_API_KEY" => "",
    "DEEPSEEK_MODEL" => "deepseek-v4-flash",
    "DEEPSEEK_BASE_URL" => "https://api.deepseek.com",
    "AI_CA_BUNDLE" => dirname(__FILE__) . DIRECTORY_SEPARATOR . "cacert.pem"
);
