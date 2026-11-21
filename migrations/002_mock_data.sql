-- =========================================================
-- COLLECTIONS
-- =========================================================

INSERT INTO users (id, username, password_hash, role) VALUES
    (1, 'admin01', 'pbkdf2_sha256$600000$DI_aylD5PT4-Ykpr5DHM2Q$7mCVfiN9t8Nir6mwFBQfVAj6Far7nQzN9rZzyayu4Ok', 'admin'),
    (2, 'admin02', 'pbkdf2_sha256$600000$1tN8kTUs9S4dUvnxUP6Glw$EMotwN3FYrS41DH8TMsGGDNB_RF_3EzimwNOj73zpjU', 'admin'),
    (3, 'user01', 'pbkdf2_sha256$600000$FTxOSBDGg5AKXzebMYtVQg$Skv71ka2vX6npKhxwKvRt2p4I3jtk38FWLWtLU9mCM8', 'user'),
    (4, 'user02', 'pbkdf2_sha256$600000$wBGKWp2JZeP4wow5YjRaWg$nbjtC9KNWsKrgZNG84UMc58Dnz01xr_b8Cigt5M3oWE', 'user'),
    (5, 'user03', 'pbkdf2_sha256$600000$Qp5a-y1UbP_rt2cboOP6Jw$jBtwji8M_6YRbwJ4tGy4viNYl7pS3gs9Ctnd43fnTIQ', 'user');

INSERT INTO collections (
    id, user_id, name, description, is_public, created_at
) VALUES
    (1, 3, 'Landscape Photography', 'Mountains, lakes, forests, and nature.', 1, '2026-01-11 10:00:00'),
    (2, 4, 'Architecture', 'Buildings and interesting structures.', 1, '2026-01-15 12:00:00'),
    (3, 5, 'Travel Memories', 'Photos collected during my travels.', 1, '2026-02-02 16:30:00'),
    (4, 3, 'Street Photography', 'Urban life and candid moments.', 1, '2026-01-13 09:30:00'),
    (5, 4, 'Food', 'Restaurants, meals, and recipes.', 1, '2026-01-20 18:00:00'),
    (6, 5, 'Wildlife', 'Animals in their natural habitats.', 1, '2026-02-03 08:00:00'),
    (7, 3, 'Minimalism', 'Simple compositions and clean designs.', 0, '2026-03-06 13:00:00');


-- =========================================================
-- POSTS
-- =========================================================

INSERT INTO posts (
    id, user_id, collection_id, title, description, image_path, created_at
) VALUES
    (1, 3, 1, 'Mountain Sunrise', 'Sunrise over a mountain range.', '/uploads/1.webp', '2026-01-12 07:15:00'),
    (2, 3, 1, 'Quiet Lake', 'A calm lake surrounded by pine trees.', '/uploads/2.jpg', '2026-01-13 08:20:00'),
    (3, 3, 1, 'Forest Trail', NULL, '/uploads/3.webp', '2026-01-14 10:00:00'),
    (4, 4, 2, 'Modern Concrete House', 'Minimalist residential architecture.', '/uploads/1.webp', '2026-01-16 11:00:00'),
    (5, 4, 2, NULL, 'An interesting facade with repeating shapes.', '/uploads/2.jpg', '2026-01-17 14:00:00'),
    (6, 5, 3, 'Old Town', 'Historic streets during a weekend trip.', '/uploads/3.webp', '2026-02-03 15:00:00'),
    (7, 3, 4, 'Rainy Street', 'Reflections on a city street after rain.', '/uploads/1.webp', '2026-01-14 17:00:00'),
    (8, 3, 4, 'Crosswalk', NULL, '/uploads/2.jpg', '2026-01-15 12:30:00'),
    (9, 4, 5, 'Sunday Brunch', 'Pancakes, berries, and coffee.', '/uploads/3.webp', '2026-01-21 10:00:00'),
    (10, 5, 6, 'Red Fox', 'A fox spotted near the forest.', '/uploads/1.webp', '2026-02-04 09:15:00'),
    (11, 5, 6, 'Wild Deer', 'Deer grazing in a meadow.', '/uploads/2.jpg', '2026-02-05 07:30:00'),
    (12, 3, 7, 'White Interior', 'Bright interior with a simple palette.', '/uploads/3.webp', '2026-03-07 11:00:00');


-- =========================================================
-- TAGS
-- =========================================================

INSERT INTO tags (id, name, created_at) VALUES
    (1, 'nature',       '2026-01-11 10:00:00'),
    (2, 'mountains',    '2026-01-11 10:05:00'),
    (3, 'water',        '2026-01-11 10:10:00'),
    (4, 'architecture', '2026-01-15 12:00:00'),
    (5, 'travel',       '2026-02-02 16:30:00'),
    (6, 'urban',        '2026-01-13 09:30:00'),
    (7, 'street',       '2026-01-13 09:35:00'),
    (8, 'food',         '2026-01-20 18:00:00'),
    (9, 'coffee',       '2026-01-20 18:05:00'),
    (10, 'wildlife',    '2026-02-03 08:00:00'),
    (11, 'animals',     '2026-02-03 08:05:00'),
    (12, 'minimal',     '2026-03-06 13:00:00'),
    (13, 'interior',    '2026-03-06 13:05:00');

-- =========================================================
-- POST_TAGS
-- =========================================================

INSERT INTO post_tags (post_id, tag_id, created_at) VALUES
    (1, 1, '2026-01-11 10:00:00'),
    (1, 2, '2026-01-11 10:05:00'),
    (1, 3, '2026-01-11 10:10:00'),
    (4, 4, '2026-01-15 12:00:00'),
    (6, 5, '2026-02-02 16:30:00'),
    (7, 6, '2026-01-13 09:30:00'),
    (7, 7, '2026-01-13 09:35:00'),
    (9, 8, '2026-01-20 18:00:00'),
    (9, 9, '2026-01-20 18:05:00'),
    (10, 10, '2026-02-03 08:00:00'),
    (10, 11, '2026-02-03 08:05:00'),
    (12, 12, '2026-03-06 13:00:00'),
    (12, 13, '2026-03-06 13:05:00');

