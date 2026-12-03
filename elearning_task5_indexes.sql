USE elearning_db;

-- Task 5A: Execution plan BEFORE creating an index
EXPLAIN
SELECT course_id, title, rating, price
FROM courses
WHERE rating >= 4.7
ORDER BY rating DESC;

-- Task 5B: Create index on rating, then check execution plan AFTER
CREATE INDEX idx_courses_rating ON courses(rating);

EXPLAIN
SELECT course_id, title, rating, price
FROM courses
WHERE rating >= 4.7
ORDER BY rating DESC;

/*
Task 5: Index Design & Query Performance Comparison
- Before Indexing (Result 1): Full table scan (type: ALL), possible_keys: NULL, key: NULL.
- Index Created: CREATE INDEX idx_courses_rating ON courses(rating);
- After Indexing (Result 2): Range scan (type: range) using idx_courses_rating.
*/