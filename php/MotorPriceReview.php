<?php

error_reporting(E_ALL ^ E_DEPRECATED);
ini_set('session.cookie_httponly', '1');
header('Content-Type: text/html; charset=UTF-8');
header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
header('Cache-Control: no-store');

$remote = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
$host = isset($_SERVER['HTTP_HOST']) ? strtolower($_SERVER['HTTP_HOST']) : '';
if (!in_array($remote, array('127.0.0.1', '::1')) || !preg_match('/^(localhost|127\.0\.0\.1|\[::1\])(:[0-9]+)?$/', $host)) {
    http_response_code(403);
    exit('This page is only available on this computer.');
}

session_name('flyeval_price_review');
session_start();
if (!isset($_SESSION['csrf'])) {
    $_SESSION['csrf'] = bin2hex(openssl_random_pseudo_bytes(24));
}

function review_html($value) {
    return htmlspecialchars(strval($value), ENT_QUOTES, 'UTF-8');
}

function review_redirect($message) {
    $_SESSION['notice'] = $message;
    header('Location: MotorPriceReview.php');
    exit;
}

$config_path = dirname(__FILE__) . '/config/price-review.local.php';
$config = is_readable($config_path) ? include $config_path : array();
$configured = is_array($config) && !empty($config['password_hash']);
$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $token = isset($_POST['csrf']) ? $_POST['csrf'] : '';
    if (!is_string($token) || $token !== $_SESSION['csrf']) {
        http_response_code(403);
        exit('Invalid form token. Reload this page and try again.');
    }
    $action = isset($_POST['action']) ? $_POST['action'] : '';
    if ($action === 'logout') {
        unset($_SESSION['authenticated']);
        session_regenerate_id(true);
        review_redirect('已退出管理员审核。');
    }
    if ($action === 'login' && $configured) {
        $attempts = isset($_SESSION['login_attempts']) ? intval($_SESSION['login_attempts']) : 0;
        $last_attempt = isset($_SESSION['last_attempt']) ? intval($_SESSION['last_attempt']) : 0;
        if ($attempts >= 5 && time() - $last_attempt < 300) {
            $error = '尝试过多，请五分钟后重试。';
        } elseif (isset($_POST['password']) && password_verify($_POST['password'], $config['password_hash'])) {
            session_regenerate_id(true);
            $_SESSION['authenticated'] = true;
            $_SESSION['auth_hash'] = $config['password_hash'];
            $_SESSION['login_attempts'] = 0;
            review_redirect('已登录。');
        } else {
            $_SESSION['login_attempts'] = $attempts + 1;
            $_SESSION['last_attempt'] = time();
            $error = '密码错误。';
        }
    } elseif ($action === 'approve' || $action === 'reject') {
        if (empty($_SESSION['authenticated']) || !$configured) {
            http_response_code(403);
            exit('Administrator login required.');
        }
        $id = isset($_POST['id']) ? intval($_POST['id']) : 0;
        $cny = isset($_POST['price_cny']) ? trim($_POST['price_cny']) : '';
        if ($id < 1 || ($action === 'approve' && (!is_numeric($cny) || floatval($cny) <= 0 || floatval($cny) > 1000000))) {
            $error = '请输入有效的人民币单价。';
        } else {
            require_once dirname(__FILE__) . '/mysql.class.php';
            $db = new sqltool();
            if (!mysql_query('START TRANSACTION')) {
                $error = '数据库事务启动失败。';
            } else {
                $result = mysql_query("SELECT id,motor_num,brand,model,source_url FROM motor_price_contribution WHERE id=$id AND status='pending_review' FOR UPDATE");
                $item = $result ? mysql_fetch_assoc($result) : false;
                if (!$item) {
                    mysql_query('ROLLBACK');
                    $error = '记录不存在或已审核，请刷新页面。';
                } else {
                    $ok = true;
                    if ($action === 'approve') {
                        $brand = mysql_real_escape_string($item['brand']);
                        $model = mysql_real_escape_string($item['model']);
                        $source_url = mysql_real_escape_string($item['source_url']);
                        $source_host = parse_url($item['source_url'], PHP_URL_HOST);
                        $source_name = mysql_real_escape_string(substr('Manual review: ' . $source_host, 0, 120));
                        $price = number_format(floatval($cny), 2, '.', '');
                        $motor_num = mysql_real_escape_string($item['motor_num']);
                        $ok = mysql_query("INSERT INTO motor_price_observation (motor_num,brand,model,amount,currency,price_cny,source_name,source_url,match_method,checked_at) VALUES ('$motor_num','$brand','$model',$price,'CNY',$price,'$source_name','$source_url','manual_review',NOW())");
                        if ($ok) {
                            $ok = mysql_query("UPDATE motor SET price='$price',price_amount=$price,price_currency='CNY',price_cny=$price,price_source_name='$source_name',price_source_url='$source_url',price_checked_at=NOW(),price_match_status='verified_manual' WHERE LOWER(TRIM(brand))=LOWER(TRIM('$brand')) AND LOWER(TRIM(REPLACE(type,'*','')))=LOWER(TRIM(REPLACE('$model','*','')))");
                        }
                    }
                    if ($ok) {
                        $status = $action === 'approve' ? 'approved' : 'rejected';
                        $ok = mysql_query("UPDATE motor_price_contribution SET status='$status',reviewed_at=NOW() WHERE id=$id AND status='pending_review'");
                        $ok = $ok && mysql_affected_rows() === 1;
                    }
                    if ($ok && mysql_query('COMMIT')) {
                        review_redirect($action === 'approve' ? '价格已核验，重新选型后即可参与推荐。' : '投稿已驳回。');
                    }
                    mysql_query('ROLLBACK');
                    $error = '审核保存失败；数据库没有更新。';
                }
            }
        }
    }
}

$notice = isset($_SESSION['notice']) ? $_SESSION['notice'] : '';
unset($_SESSION['notice']);
$authenticated = $configured && !empty($_SESSION['authenticated'])
    && isset($_SESSION['auth_hash']) && $_SESSION['auth_hash'] === $config['password_hash'];
$items = array();
$pending_count = 0;
if ($authenticated) {
    require_once dirname(__FILE__) . '/mysql.class.php';
    $db = new sqltool();
    $count_result = mysql_query("SELECT COUNT(*) AS total FROM motor_price_contribution WHERE status='pending_review'");
    if ($count_result) {
        $count_row = mysql_fetch_assoc($count_result);
        $pending_count = intval($count_row['total']);
    }
    $result = mysql_query("SELECT c.id,c.motor_num,c.brand,c.model,c.amount,c.currency,c.source_url,c.note,c.created_at,m.price_cny,m.price_match_status FROM motor_price_contribution c LEFT JOIN motor m ON m.num=c.motor_num WHERE c.status='pending_review' GROUP BY c.id ORDER BY c.created_at ASC,c.id ASC LIMIT 100");
    if ($result) {
        while ($row = mysql_fetch_assoc($result)) {
            $items[] = $row;
        }
    } else {
        $error = '无法读取待核验列表。';
    }
}
?><!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>管理员价格核验 · FlyEval</title>
<style>
body{margin:0;background:#f4f6f5;color:#22302b;font:15px/1.55 "Microsoft YaHei",Arial,sans-serif}header{background:#fff;border-bottom:1px solid #d9e0dc}header>div,main{max-width:1040px;margin:auto;padding:20px 24px}header>div{display:flex;align-items:center;justify-content:space-between;gap:16px}h1{font-size:22px;margin:0}h2{font-size:17px;margin:0 0 8px}a{color:#075d72}button{cursor:pointer;border:0;border-radius:5px;padding:9px 15px;background:#146b60;color:#fff;font:inherit}button.reject{background:#ac4540}button.plain{background:#e6ebea;color:#24332e}input{box-sizing:border-box;border:1px solid #aabbb4;border-radius:5px;padding:8px 10px;font:inherit;max-width:100%}.login{max-width:400px;background:#fff;border:1px solid #d9e0dc;padding:24px}.login label,.review label{display:block;margin:12px 0 6px;font-weight:600}.login input{width:100%}.message{padding:10px 12px;background:#e4f2ec;border-left:3px solid #14765d;margin:0 0 16px}.error{background:#fae8e5;border-left-color:#ad4840}.summary{margin:0 0 18px;color:#50625a}.item{background:#fff;border:1px solid #d9e0dc;margin:0 0 12px;padding:18px}.item-head{display:flex;justify-content:space-between;gap:12px;align-items:baseline}.item-head h2{overflow-wrap:anywhere}.meta{color:#586b62;margin:5px 0}.source{overflow-wrap:anywhere}.review{display:flex;align-items:end;gap:12px;flex-wrap:wrap;margin-top:12px}.review label{margin:0}.review input{display:block;width:180px;margin-top:5px}.review button{min-height:41px}.logout{display:inline}small{color:#566860}@media(max-width:600px){header>div,main{padding:16px}.item-head{display:block}.review label,.review input{width:100%}}
</style></head><body><header><div><h1>管理员价格核验</h1><a href="../recalc.html">返回选型</a></div></header><main>
<?php if ($notice !== ''): ?><p class="message"><?php echo review_html($notice); ?></p><?php endif; ?>
<?php if ($error !== ''): ?><p class="message error"><?php echo review_html($error); ?></p><?php endif; ?>
<?php if (!$configured): ?>
<p class="message error">审核密码尚未设置。请在本机运行 tools/setup_price_review.ps1 初始化管理员密码。</p>
<?php elseif (!$authenticated): ?>
<form class="login" method="post"><h2>管理员登录</h2><p>仅允许从本机访问。输入审核密码后可查看用户提交的价格。</p><input type="hidden" name="csrf" value="<?php echo review_html($_SESSION['csrf']); ?>"><input type="hidden" name="action" value="login"><label for="password">审核密码</label><input id="password" type="password" name="password" autocomplete="current-password" required><p><button type="submit">登录</button></p></form>
<?php else: ?>
<form class="logout" method="post"><input type="hidden" name="csrf" value="<?php echo review_html($_SESSION['csrf']); ?>"><input type="hidden" name="action" value="logout"><button class="plain" type="submit">退出登录</button></form>
<p class="summary">待核验 <?php echo $pending_count; ?> 条，按提交时间显示最早的 100 条。请先打开来源链接核对电机型号与单个电机价格。</p>
<?php if (!$items): ?><p>目前没有待核验的价格投稿。</p><?php endif; ?>
<?php foreach ($items as $item): ?>
<article class="item"><div class="item-head"><h2><?php echo review_html($item['brand'] . ' ' . $item['model']); ?></h2><small>#<?php echo intval($item['id']); ?> · <?php echo review_html($item['created_at']); ?></small></div>
<p class="meta">用户提交：<?php echo review_html($item['amount'] . ' ' . $item['currency']); ?> / 个<?php if ($item['price_cny'] !== null): ?>；当前库价：¥<?php echo review_html($item['price_cny']); ?>（<?php echo review_html($item['price_match_status']); ?>）<?php endif; ?></p>
<p class="source">来源：<a href="<?php echo review_html($item['source_url']); ?>" target="_blank" rel="noopener noreferrer"><?php echo review_html($item['source_url']); ?></a></p>
<?php if ($item['note'] !== ''): ?><p class="meta">备注：<?php echo review_html($item['note']); ?></p><?php endif; ?>
<form class="review" method="post"><input type="hidden" name="csrf" value="<?php echo review_html($_SESSION['csrf']); ?>"><input type="hidden" name="id" value="<?php echo intval($item['id']); ?>"><label>核验后的人民币单价<input type="number" name="price_cny" min="0.01" max="1000000" step="0.01" value="<?php echo $item['currency'] === 'CNY' ? review_html($item['amount']) : ''; ?>" placeholder="外币请换算为人民币"></label><button type="submit" name="action" value="approve" onclick="return confirm('确认来源、型号和人民币单价均已核对？')">核验通过</button><button class="reject" type="submit" name="action" value="reject" onclick="return confirm('确定驳回这条投稿？')">驳回</button></form></article>
<?php endforeach; ?>
<?php endif; ?>
</main></body></html>
