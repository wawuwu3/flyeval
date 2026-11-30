<?php

if (!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"]) == "xmlhttprequest")) {
    exit("Access Denied!");
}

function selection_v2_feedback_response($success, $error) {
    header("Content-Type: application/json; charset=UTF-8");
    echo json_encode(array(
        "success" => $success ? true : false,
        "error" => $error
    ));
    exit;
}

function selection_v2_feedback_text($value, $max_len) {
    if (!is_string($value)) {
        if (is_numeric($value)) {
            $value = strval($value);
        } else {
            return "";
        }
    }
    $value = trim($value);
    if (strlen($value) > $max_len) {
        $value = substr($value, 0, $max_len);
    }
    return $value;
}

function selection_v2_feedback_number($value, $fallback) {
    if (is_numeric($value)) {
        return floatval($value);
    }
    return $fallback;
}

function selection_v2_feedback_int($value, $fallback) {
    if (is_numeric($value)) {
        return intval($value);
    }
    return $fallback;
}

function selection_v2_feedback_allowed($value, $allowed, $fallback) {
    $value = selection_v2_feedback_text($value, 64);
    if (in_array($value, $allowed)) {
        return $value;
    }
    return $fallback;
}

function selection_v2_feedback_sanitize_tags($tags) {
    $allowed = array(
        "top_results_ok",
        "more_endurance",
        "more_payload",
        "more_safety",
        "more_speed",
        "more_lightweight",
        "top1_unreasonable",
        "too_few_results",
        "free_text"
    );
    $out = array();
    if (!is_array($tags)) {
        return $out;
    }
    foreach ($tags as $tag) {
        $tag = selection_v2_feedback_text($tag, 64);
        if (in_array($tag, $allowed) && !in_array($tag, $out)) {
            $out[] = $tag;
        }
    }
    return $out;
}

function selection_v2_feedback_sanitize_mission($mission) {
    if (!is_array($mission)) {
        $mission = array();
    }
    return array(
        "copter_type" => selection_v2_feedback_text(isset($mission["copter_type"]) ? $mission["copter_type"] : "4:1", 16),
        "weight_sign" => selection_v2_feedback_int(isset($mission["weight_sign"]) ? $mission["weight_sign"] : 1, 1),
        "total_weight" => selection_v2_feedback_number(isset($mission["total_weight"]) ? $mission["total_weight"] : 0, 0),
        "hover_time" => selection_v2_feedback_number(isset($mission["hover_time"]) ? $mission["hover_time"] : 0, 0),
        "altitude" => selection_v2_feedback_number(isset($mission["altitude"]) ? $mission["altitude"] : 0, 0),
        "speed" => selection_v2_feedback_number(isset($mission["speed"]) ? $mission["speed"] : 0, 0),
        "design_purpose" => selection_v2_feedback_int(isset($mission["design_purpose"]) ? $mission["design_purpose"] : 0, 0),
        "data_source" => selection_v2_feedback_int(isset($mission["data_source"]) ? $mission["data_source"] : 0, 0)
    );
}

function selection_v2_feedback_sanitize_levels($levels) {
    $allowed = array("off", "low", "medium", "high", "priority");
    $keys = array("cost_effectiveness", "lightweight", "agility", "endurance", "payload", "safety");
    $out = array();
    if (!is_array($levels)) {
        $levels = array();
    }
    if (!isset($levels["endurance"]) && isset($levels["efficiency"])) {
        $levels["endurance"] = $levels["efficiency"];
    }
    foreach ($keys as $key) {
        $out[$key] = selection_v2_feedback_allowed(isset($levels[$key]) ? $levels[$key] : "medium", $allowed, "medium");
    }
    return $out;
}

function selection_v2_feedback_sanitize_result($result) {
    if (!is_array($result)) {
        $result = array();
    }
    return array(
        "result_count" => selection_v2_feedback_int(isset($result["result_count"]) ? $result["result_count"] : 0, 0),
        "top1_motor" => selection_v2_feedback_text(isset($result["top1_motor"]) ? $result["top1_motor"] : "", 160),
        "top1_esc" => selection_v2_feedback_text(isset($result["top1_esc"]) ? $result["top1_esc"] : "", 160),
        "top1_prop" => selection_v2_feedback_text(isset($result["top1_prop"]) ? $result["top1_prop"] : "", 160),
        "top1_battery" => selection_v2_feedback_text(isset($result["top1_battery"]) ? $result["top1_battery"] : "", 160),
        "top1_frame" => selection_v2_feedback_text(isset($result["top1_frame"]) ? $result["top1_frame"] : "", 80),
        "top1_hover" => selection_v2_feedback_text(isset($result["top1_hover"]) ? $result["top1_hover"] : "", 80),
        "top1_payload_margin" => selection_v2_feedback_text(isset($result["top1_payload_margin"]) ? $result["top1_payload_margin"] : "", 80),
        "top1_speed" => selection_v2_feedback_text(isset($result["top1_speed"]) ? $result["top1_speed"] : "", 80)
    );
}

$raw = file_get_contents("php://input");
if ($raw === false || $raw === "") {
    selection_v2_feedback_response(false, "empty_body");
}
if (strlen($raw) > 20000) {
    selection_v2_feedback_response(false, "body_too_large");
}

$data = json_decode($raw, true);
if (!is_array($data)) {
    selection_v2_feedback_response(false, "invalid_json");
}

$feedback = isset($data["feedback"]) && is_array($data["feedback"]) ? $data["feedback"] : array();
$preference = isset($data["preference"]) && is_array($data["preference"]) ? $data["preference"] : array();

$rating = selection_v2_feedback_allowed(isset($feedback["rating"]) ? $feedback["rating"] : "", array("useful", "not_suitable"), "not_suitable");
$entry = array(
    "time" => date("c"),
    "version" => "2.1",
    "session_id" => selection_v2_feedback_text(isset($data["session_id"]) ? $data["session_id"] : "", 96),
    "request_id" => selection_v2_feedback_text(isset($data["request_id"]) ? $data["request_id"] : "", 96),
    "event" => "explicit_feedback",
    "feedback" => array(
        "rating" => $rating,
        "tags" => selection_v2_feedback_sanitize_tags(isset($feedback["tags"]) ? $feedback["tags"] : array()),
        "note" => selection_v2_feedback_text(isset($feedback["note"]) ? $feedback["note"] : "", 1000)
    ),
    "mission" => selection_v2_feedback_sanitize_mission(isset($data["mission"]) ? $data["mission"] : array()),
    "preference" => array(
        "source" => selection_v2_feedback_text(isset($preference["source"]) ? $preference["source"] : "", 32),
        "levels" => selection_v2_feedback_sanitize_levels(isset($preference["levels"]) ? $preference["levels"] : array())
    ),
    "result" => selection_v2_feedback_sanitize_result(isset($data["result"]) ? $data["result"] : array())
);

$dir = dirname(dirname(dirname(__FILE__))) . DIRECTORY_SEPARATOR . "logreport";
if (!is_dir($dir)) {
    @mkdir($dir, 0777, true);
}
if (!is_dir($dir) || !is_writable($dir)) {
    $dir = dirname(dirname(__FILE__)) . DIRECTORY_SEPARATOR . "logreport";
    if (!is_dir($dir)) {
        @mkdir($dir, 0777, true);
    }
}
if (!is_dir($dir) || !is_writable($dir)) {
    selection_v2_feedback_response(false, "log_not_writable");
}

$line = json_encode($entry) . "\n";
$ok = @file_put_contents($dir . DIRECTORY_SEPARATOR . "selection_v2_feedback.log", $line, FILE_APPEND);
if ($ok === false) {
    selection_v2_feedback_response(false, "write_failed");
}

selection_v2_feedback_response(true, "");

?>
