-- =========================================================
-- COLLECTIONS
-- =========================================================

INSERT INTO collections (id, name, description, is_public, created_at) VALUES
    (1, 'Landscape Photography', 'Mountains, lakes, forests, and nature.', 1, '2026-01-11 10:00:00'),
    (2, 'Architecture', 'Buildings and interesting structures.', 1, '2026-01-15 12:00:00'),
    (3, 'Travel Memories', 'Photos collected during my travels.', 1, '2026-02-02 16:30:00'),
    (4, 'Street Photography', 'Urban life and candid moments.', 1, '2026-01-13 09:30:00'),
    (5, 'Food', 'Restaurants, meals, and recipes.', 1, '2026-01-20 18:00:00'),
    (6, 'Wildlife', 'Animals in their natural habitats.', 1, '2026-02-03 08:00:00'),
    (7, 'Minimalism', 'Simple compositions and clean designs.', 0, '2026-03-06 13:00:00');


-- =========================================================
-- POSTS
-- =========================================================

INSERT INTO posts (
    id, collection_id, title, description, image_path, created_at
) VALUES
    (1, 1, 'Mountain Sunrise', 'Sunrise over a mountain range.', './uploads/uploads/1.webp', '2026-01-12 07:15:00'),
    (2, 1, 'Quiet Lake', 'A calm lake surrounded by pine trees.', './uploads/2.webp', '2026-01-13 08:20:00'),
    (3, 1, 'Forest Trail', NULL, './uploads/3.webp', '2026-01-14 10:00:00'),
    (4, 2, 'Modern Concrete House', 'Minimalist residential architecture.', './uploads/1.webp', '2026-01-16 11:00:00'),
    (5, 2, NULL, 'An interesting facade with repeating shapes.', './uploads/2.webp', '2026-01-17 14:00:00'),
    (6, 3, 'Old Town', 'Historic streets during a weekend trip.', './uploads/3.webp', '2026-02-03 15:00:00'),
    (7, 4, 'Rainy Street', 'Reflections on a city street after rain.', './uploads/1.webp', '2026-01-14 17:00:00'),
    (8, 4, 'Crosswalk', NULL, './uploads/2.webp', '2026-01-15 12:30:00'),
    (9, 5, 'Sunday Brunch', 'Pancakes, berries, and coffee.', './uploads/3.webp', '2026-01-21 10:00:00'),
    (10, 6, 'Red Fox', 'A fox spotted near the forest.', './uploads/4.webp', '2026-02-04 09:15:00'),
    (11, 6, 'Wild Deer', 'Deer grazing in a meadow.', './uploads/5.webp', '2026-02-05 07:30:00'),
    (12, 7, 'White Interior', 'Bright interior with a simple palette.', './uploads/6.webp', '2026-03-07 11:00:00');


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

