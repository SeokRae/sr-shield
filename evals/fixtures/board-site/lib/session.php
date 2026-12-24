<?php

session_start(['cookie_httponly' => true, 'cookie_samesite' => 'Lax']);

function current_user_id(): int
{
    if (empty($_SESSION['user_id'])) {
        http_response_code(401);
        exit('login required');
    }
    return (int) $_SESSION['user_id'];
}
