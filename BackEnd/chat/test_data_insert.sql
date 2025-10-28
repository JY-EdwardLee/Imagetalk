-- 캔버스 테스트용 더미 데이터 SQL
-- 서버 MySQL에 직접 실행

-- 1. 프로젝트 생성 (projects 테이블)
INSERT INTO projects (name, description, is_private, max_members, owner_id, invite_url)
VALUES ('테스트 프로젝트', '캔버스 테스트용 프로젝트', FALSE, 10, 4, 'test-invite-url');

-- 2. 프로젝트 멤버 추가 (project_members 테이블)
INSERT INTO project_members (project_id, user_id, role)
VALUES (1, 4, 'OWNER'), (1, 5, 'MEMBER');

-- 3. 미디어 파일 생성 (media_files 테이블)
INSERT INTO media_files (project_id, message_id, uploader_id, file_name, file_url, version)
VALUES (1, NULL, 4, 'test_image.png', 'https://example.com/images/test_image.png', 1);

-- 4. 캔버스 방 생성 (canvas_rooms 테이블)
INSERT INTO canvas_rooms (media_id, project_id, created_by)
VALUES (1, 1, 4);

-- 5. 캔버스 레이어 생성 (canvas_layers 테이블)
INSERT INTO canvas_layers (canvas_id, user_id, layer_name, is_visible)
VALUES 
    (1, 4, 'User 4`s Layer', TRUE),
    (1, 5, 'User 5`s Layer', TRUE);

-- 6. 캔버스 객체 생성 (canvas_layer_objects 테이블)
-- User 4의 객체
INSERT INTO canvas_layer_objects (canvas_layer_id, object_type, x, y, fill, z_index)
VALUES 
    (1, 'LINE', 10, 20, '#FF0000', 0),
    (1, 'RECTANGLE', 50, 60, '#00FF00', 1);

-- User 5의 객체
INSERT INTO canvas_layer_objects (canvas_layer_id, object_type, x, y, fill, z_index)
VALUES 
    (2, 'CIRCLE', 150, 150, '#0000FF', 0),
    (2, 'PEN', 200, 200, '#FFFF00', 1);

-- 확인 쿼리
SELECT * FROM media_files;
SELECT * FROM canvas_rooms;
SELECT * FROM canvas_layers;
SELECT * FROM canvas_layer_objects;

