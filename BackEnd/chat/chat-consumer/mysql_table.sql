-- =====================================
-- users (유저 정보)
-- =====================================
CREATE TABLE users (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    nickname VARCHAR(50) NOT NULL,
    language VARCHAR(50) NOT NULL,
    profile_image VARCHAR(255),
    social_provider ENUM('google','kakao','naver') NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =====================================
-- user_token (유저 토큰 정보)
-- =====================================
CREATE TABLE user_token (
    user_id BIGINT,
    email VARCHAR(100),
    name VARCHAR(100),
    nickname VARCHAR(50),
    gender VARCHAR(10),
    user_role VARCHAR(50),
    profile_image_url VARCHAR(255),
    social_provider ENUM('google','kakao','naver')
);

-- =====================================
-- friends (친구 정보)
-- =====================================
CREATE TABLE friends (
    friend_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    requester_id BIGINT NOT NULL,
    receiver_id BIGINT NOT NULL,
    status ENUM('PENDING','ACCEPTED') DEFAULT 'PENDING',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_friend (requester_id, receiver_id)
);

-- =====================================
-- projects (프로젝트/채팅방)
-- =====================================
CREATE TABLE projects (
    project_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    is_private BOOLEAN DEFAULT FALSE,
    max_members INT DEFAULT 10,
    owner_id BIGINT NOT NULL,
    invite_url VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- project_members (프로젝트 멤버)
-- =====================================
CREATE TABLE project_members (
    project_member_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    project_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    role ENUM('OWNER','MEMBER') DEFAULT 'MEMBER',
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_project_user (project_id, user_id)
);

-- =====================================
-- project_invites (프로젝트 초대)
-- =====================================
CREATE TABLE project_invites (
    invite_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    project_id BIGINT NOT NULL,
    sender_id BIGINT NOT NULL,
    receiver_id BIGINT NOT NULL,
    status ENUM('PENDING','ACCEPTED','REJECTED') DEFAULT 'PENDING',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- message_mentions (멘션)
-- =====================================
CREATE TABLE message_mentions (
    mention_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    message_id BIGINT NOT NULL,
    mentioned_user_id BIGINT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- messages (메시지)
-- =====================================
CREATE TABLE messages (
    message_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    project_id BIGINT NOT NULL,
    sender_id BIGINT NOT NULL,
    content TEXT,
    message_type ENUM('TEXT','IMAGE','NOTICE','SYSTEM') DEFAULT 'TEXT',
    canvas_id BIGINT NULL,
    reply_to BIGINT NULL,
    is_deleted BOOLEAN DEFAULT FALSE,
    is_updated BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =====================================
-- media_files (이미지)
-- =====================================
CREATE TABLE media_files (
    media_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    project_id BIGINT NOT NULL,
    message_id BIGINT NULL,
    uploader_id BIGINT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_url VARCHAR(255) NOT NULL,
    version INT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- canvas_rooms (이미지 피드백 페이지)
-- =====================================
CREATE TABLE canvas_rooms (
    canvas_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    media_id BIGINT NOT NULL,
    creator_id BIGINT NOT NULL,
    project_id BIGINT NOT NULL,
    title VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- media_bookmarks (북마크)
-- =====================================
CREATE TABLE media_bookmarks (
    bookmark_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    media_id BIGINT NOT NULL,
    project_id BIGINT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_user_media (user_id, media_id)
);

-- =====================================
-- canvas_layers (캔버스 레이어, 유저별)
-- =====================================
CREATE TABLE canvas_layers (
    canvas_layer_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    canvas_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    layer_name VARCHAR(100) NOT NULL,
    is_visible BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- canvas_layer_objects (레이어 객체)
-- =====================================
CREATE TABLE canvas_layer_objects (
    canvas_layer_object_id BIGINT PRIMARY KEY,  -- AUTO_INCREMENT 제거 (Redis에서 생성한 ID 사용)
    canvas_layer_id BIGINT NOT NULL,
    object_type ENUM('LINE','RECTANGLE','CIRCLE','PEN') NOT NULL,
    x INT NULL,
    y INT NULL,
    points JSON NULL,
    fill VARCHAR(20) NULL,
    stroke VARCHAR(20) NULL,
    radius INT NULL,
    width INT NULL,
    height INT NULL,
    z_index INT DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =====================================
-- canvas_layer_comments (말풍선)
-- =====================================
CREATE TABLE canvas_layer_comments (
    layer_comment_id BIGINT PRIMARY KEY,  -- AUTO_INCREMENT 제거 (Redis에서 생성한 ID 사용)
    canvas_layer_id BIGINT NOT NULL,
    x INT NOT NULL,
    y INT NOT NULL,
    creator_id BIGINT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =====================================
-- canvas_comment_threads (말풍선/쓰레드)
-- =====================================
CREATE TABLE canvas_comment_threads (
    thread_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    layer_comment_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =====================================
-- notifications (알림/프로젝트)
-- =====================================
CREATE TABLE notifications (
    project_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    is_private BOOLEAN DEFAULT FALSE,
    max_members INT DEFAULT 10,
    owner_id BIGINT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
