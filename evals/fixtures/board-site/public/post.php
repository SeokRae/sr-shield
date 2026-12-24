<?php
require __DIR__ . '/../lib/session.php';
require __DIR__ . '/../lib/db.php';
require __DIR__ . '/../lib/html.php';

current_user_id();
$statement = db()->prepare('SELECT id, title, body FROM posts WHERE id = ?');
$statement->execute([(int) ($_GET['id'] ?? 0)]);
$post = $statement->fetch(PDO::FETCH_ASSOC);
if (!$post) {
    http_response_code(404);
    exit('not found');
}
?>
<!doctype html>
<meta charset="utf-8">
<title><?= h($post['title']) ?></title>
<h1><?= h($post['title']) ?></h1>
<p><?= nl2br(h($post['body'])) ?></p>
