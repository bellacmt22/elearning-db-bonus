USE elearning_db;

SELECT COUNT(*) AS category_count FROM categories;
SELECT COUNT(*) AS course_count FROM courses;
SELECT COUNT(*) AS instructor_count FROM instructors;
SELECT COUNT(*) AS enrollment_count FROM enrollments;

USE elearning_db;

-- Query 1: Top-rated courses sorted from highest to lowest rating
SELECT course_id, title, rating, price
FROM courses
WHERE rating >= 4.5
ORDER BY rating DESC, course_id ASC;

-- Query 2: Aggregate analysis of courses and average price by category
SELECT 
    category_id,
    COUNT(*) AS total_courses,
    AVG(price) AS avg_price
FROM courses
GROUP BY category_id
ORDER BY total_courses DESC;

-- Query 3: Multi-table JOIN showing courses with category name and instructor name
SELECT 
    c.course_id,
    c.title,
    cat.category_name,
    inst.instructor_name,
    c.price,
    c.rating
FROM courses c
LEFT JOIN categories cat ON c.category_id = cat.category_id
LEFT JOIN instructors inst ON c.instructor_id = inst.instructor_id
ORDER BY c.course_id ASC;

-- Query 4: Subquery finding courses priced above the overall average price
SELECT 
    course_id,
    title,
    price,
    rating
FROM courses
WHERE price > (
    SELECT AVG(price)
    FROM courses
)
ORDER BY price DESC;

-- Query 5: Instructors offering more than 1 course and their average rating
SELECT 
    inst.instructor_id,
    inst.instructor_name,
    COUNT(c.course_id) AS course_count,
    AVG(c.rating) AS avg_rating
FROM instructors inst
JOIN courses c ON inst.instructor_id = c.instructor_id
GROUP BY inst.instructor_id, inst.instructor_name
HAVING COUNT(c.course_id) > 1
ORDER BY course_count DESC, avg_rating DESC;

-- Query 6: VIEW summarizing course count, average price, and average rating by category
CREATE OR REPLACE VIEW category_course_summary AS
SELECT 
    cat.category_id,
    cat.category_name,
    COUNT(c.course_id) AS total_courses,
    AVG(c.price) AS avg_price,
    AVG(c.rating) AS avg_rating
FROM categories cat
LEFT JOIN courses c ON cat.category_id = c.category_id
GROUP BY cat.category_id, cat.category_name;

-- Verify the view
SELECT * FROM category_course_summary;

-- Query 7: Stored procedure to fetch courses in a given category
DELIMITER //

CREATE PROCEDURE GetCoursesByCategory(IN p_category_name VARCHAR(100))
BEGIN
    SELECT 
        c.course_id,
        c.title,
        cat.category_name,
        c.price,
        c.rating
    FROM courses c
    JOIN categories cat ON c.category_id = cat.category_id
    WHERE cat.category_name = p_category_name
    ORDER BY c.rating DESC;
END //

DELIMITER ;

-- Test calling the procedure
CALL GetCoursesByCategory('Programming & IT');

-- Query 8: Enrollment count and completion count per course
SELECT 
    c.course_id,
    c.title,
    COUNT(e.enrollment_id) AS total_enrollments,
    SUM(CASE WHEN e.completion_status = 'Completed' THEN 1 ELSE 0 END) AS completed_count
FROM courses c
LEFT JOIN enrollments e ON c.course_id = e.course_id
GROUP BY c.course_id, c.title
ORDER BY total_enrollments DESC, c.course_id ASC;