-- Update product catalog images (run against your DB)
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1550583724-b2692b85b150?w=400' WHERE LOWER(name) LIKE '%milk%';
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400' WHERE LOWER(name) LIKE '%curd%' OR LOWER(name) LIKE '%yogurt%';
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1628088062854-d1870b4553da?w=400' WHERE LOWER(name) LIKE '%paneer%';
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?w=400' WHERE LOWER(name) LIKE '%ghee%';
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1559598467-f8b76c8155d0?w=400' WHERE LOWER(name) LIKE '%butter%';
UPDATE products SET image_url = 'https://images.unsplash.com/photo-1563636619-e9143da7973b?w=400' WHERE image_url IS NULL;
