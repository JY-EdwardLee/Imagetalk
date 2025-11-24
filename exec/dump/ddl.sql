create database image_talk;
use image_talk;

create table alembic_version
(
    version_num varchar(32) not null
        primary key
);

create table canvas_rooms
(
    canvas_id  bigint auto_increment
        primary key,
    media_id   bigint                   not null,
    project_id bigint                   not null,
    created_at datetime default (now()) null,
    creator_id bigint                   not null,
    file_url   varchar(255)             null
);

create table canvas_layers
(
    canvas_layer_id bigint auto_increment
        primary key,
    canvas_id       bigint                   not null,
    user_id         bigint                   not null,
    layer_name      varchar(100)             not null,
    is_visible      tinyint(1)               null,
    created_at      datetime default (now()) null,
    constraint canvas_layers_ibfk_1
        foreign key (canvas_id) references canvas_rooms (canvas_id)
);

create table canvas_layer_comments
(
    layer_comment_id bigint                   not null
        primary key,
    canvas_layer_id  bigint                   not null,
    x                float                    not null,
    y                float                    not null,
    creator_id       bigint                   not null,
    created_at       datetime default (now()) null,
    profile_image    varchar(255)             null,
    constraint canvas_layer_comments_ibfk_1
        foreign key (canvas_layer_id) references canvas_layers (canvas_layer_id)
);

create table canvas_comment_threads
(
    thread_id        bigint                   not null
        primary key,
    layer_comment_id bigint                   not null,
    user_id          bigint                   not null,
    content          text                     not null,
    created_at       datetime default (now()) null,
    updated_at       datetime default (now()) null,
    constraint canvas_comment_threads_ibfk_1
        foreign key (layer_comment_id) references canvas_layer_comments (layer_comment_id)
);

create index ix_canvas_comment_threads_layer_comment_id
    on canvas_comment_threads (layer_comment_id);

create index ix_canvas_layer_comments_canvas_layer_id
    on canvas_layer_comments (canvas_layer_id);

create table canvas_layer_objects
(
    canvas_layer_object_id bigint                   not null
        primary key,
    canvas_layer_id        bigint                   not null,
    object_type            varchar(20)              not null,
    x                      float                    null,
    y                      float                    null,
    points                 json                     null,
    fill                   varchar(20)              null,
    stroke                 varchar(20)              null,
    radius                 float                    null,
    width                  float                    null,
    height                 float                    null,
    z_index                int                      null,
    created_at             datetime default (now()) null,
    updated_at             datetime default (now()) null,
    constraint canvas_layer_objects_ibfk_1
        foreign key (canvas_layer_id) references canvas_layers (canvas_layer_id)
);

create index ix_canvas_layer_objects_canvas_layer_id
    on canvas_layer_objects (canvas_layer_id);

create index ix_canvas_layers_canvas_id
    on canvas_layers (canvas_id);

create index ix_canvas_layers_user_id
    on canvas_layers (user_id);

create index ix_canvas_rooms_media_id
    on canvas_rooms (media_id);

create index ix_canvas_rooms_project_id
    on canvas_rooms (project_id);

create table friends
(
    friend_id    bigint auto_increment
        primary key,
    requester_id bigint                                              not null,
    receiver_id  bigint                                              not null,
    status       enum ('PENDING', 'ACCEPTED', 'REJECTED', 'BLOCKED') not null,
    created_at   datetime default (now())                            null,
    constraint unique_friend
        unique (requester_id, receiver_id)
);

create index receiver_id
    on friends (receiver_id);

create table media_file
(
    id          int auto_increment
        primary key,
    project_id  int          not null,
    message_id  int          null,
    uploader_id int          not null,
    file_name   varchar(255) not null,
    file_url    varchar(255) not null,
    version     int          not null,
    created_at  datetime     not null,
    updated_at  datetime     not null,
    tag         varchar(255) null
);

create index ix_media_file_id
    on media_file (id);

create table messages
(
    message_id   bigint                                     not null
        primary key,
    project_id   bigint                                     not null,
    sender_id    bigint                                     not null,
    content      text                                       null,
    message_type enum ('TEXT', 'IMAGE', 'NOTICE', 'SYSTEM') not null,
    reply_to     bigint                                     null,
    is_deleted   tinyint(1)                                 null,
    is_updated   tinyint(1)                                 null,
    created_at   datetime   default (now())                 null,
    updated_at   datetime   default (now())                 null,
    canvas_id    bigint                                     null,
    is_schedule  tinyint(1) default 0                       null
);

create table notifications
(
    notification_id bigint auto_increment
        primary key,
    user_id         bigint                                     not null,
    type            enum ('FRIEND_REQUEST', 'SCHEDULE_ENDING') not null,
    title           varchar(255)                               not null,
    content         text                                       null,
    related_id      bigint                                     null,
    is_read         tinyint(1) default 0                       null,
    created_at      datetime   default CURRENT_TIMESTAMP       null
);

create index idx_created_at
    on notifications (created_at);

create index idx_is_read
    on notifications (is_read);

create index idx_user_id
    on notifications (user_id);

create table project_members
(
    project_member_id bigint auto_increment
        primary key,
    project_id        bigint                   not null,
    user_id           bigint                   not null,
    role              enum ('OWNER', 'MEMBER') null,
    joined_at         datetime default (now()) null,
    constraint unique_project_user
        unique (project_id, user_id)
);

create table projects
(
    project_id   bigint auto_increment
        primary key,
    name         varchar(100)             not null,
    description  text                     null,
    is_private   tinyint(1)               null,
    max_members  int                      null,
    owner_id     bigint                   not null,
    invite_url   varchar(255)             null,
    created_at   datetime default (now()) null,
    member_count int                      null
);

create table schedule
(
    id          int auto_increment
        primary key,
    project_id  int          null,
    user_id     int          not null,
    name        varchar(255) not null,
    description varchar(255) null,
    start_date  datetime     not null,
    end_date    datetime     not null,
    created_at  datetime     not null,
    updated_at  datetime     not null,
    color       varchar(255) not null
);

create index ix_schedule_id
    on schedule (id);

create table schedule_attendee
(
    schedule_id int                      not null,
    user_id     int                      not null,
    created_at  datetime default (now()) not null,
    updated_at  datetime                 not null,
    primary key (schedule_id, user_id),
    constraint schedule_attendee_ibfk_1
        foreign key (schedule_id) references schedule (id)
            on delete cascade
);

create table users
(
    user_id         bigint auto_increment
        primary key,
    email           varchar(100)                      not null,
    name            varchar(50)                       not null,
    nickname        varchar(50)                       not null,
    language        varchar(50)                       not null,
    profile_image   varchar(255)                      null,
    created_at      datetime default (now())          null,
    updated_at      datetime default (now())          null,
    social_provider enum ('google', 'kakao', 'naver') not null,
    is_deleted      tinyint(1)                        null,
    social_id       varchar(100)                      not null,
    constraint email
        unique (email),
    constraint unique_social_account
        unique (social_provider, social_id)
);

create table bookmarks
(
    bookmark_id bigint auto_increment
        primary key,
    user_id     bigint   null,
    media_id    bigint   null,
    created_at  datetime null,
    constraint bookmarks_ibfk_1
        foreign key (user_id) references users (user_id)
);

create index user_id
    on bookmarks (user_id);

create table user_token
(
    user_token_id bigint auto_increment
        primary key,
    user_id       bigint                   not null,
    refresh_token varchar(500)             not null,
    expired_at    datetime                 not null,
    created_at    datetime default (now()) null,
    constraint refresh_token
        unique (refresh_token),
    constraint user_token_ibfk_1
        foreign key (user_id) references users (user_id)
            on delete cascade
);

create index user_id
    on user_token (user_id);

