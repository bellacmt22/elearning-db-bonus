USE elearning_db;

INSERT INTO instructors (instructor_id, instructor_name, job_title)
VALUES
  (9685726, 'Jose Portilla', 'Head of Data Science'),
  (31334738, 'Dr. Angela Yu', 'Developer and Lead Instructor'),
  (4466306, 'Colt Steele', 'Developer and Bootcamp Instructor'),
  (13952972, 'Maximilian Schwarzmüller', 'AWS Certified Instructor');
  
  SELECT * FROM instructors;
  
  INSERT INTO categories (category_id, category_name)
VALUES
  (1, 'Data Science'),
  (2, 'Web Development'),
  (3, 'Cloud Computing');
  
  SELECT * FROM categories;
  
 INSERT INTO courses (course_id, title, price, rating, category_id, instructor_id)
VALUES
  (101, 'Python for Data Science', 89.99, 4.70, 1, 9685726),
  (102, 'The Complete Web Bootcamp', 79.99, 4.80, 2, 31334738),
  (103, 'Modern Full-Stack Course', 69.99, 4.60, 2, 4466306),
  (104, 'AWS Solutions Architect', 94.99, 4.75, 3, 13952972);
  
  SELECT * FROM courses;
  
  INSERT INTO students (student_id, first_name, last_name, email)
VALUES
  (1, 'Alice', 'Chen', 'alice.chen@example.com'),
  (2, 'Marcus', 'Tan', 'marcus.tan@example.com'),
  (3, 'Priya', 'Nair', 'priya.nair@example.com');

SELECT * FROM students;

INSERT INTO enrollments (enrollment_id, student_id, course_id, completion_status)
VALUES
  (1, 1, 101, 'Completed'),
  (2, 1, 102, 'In Progress'),
  (3, 2, 103, 'Completed'),
  (4, 3, 104, 'In Progress');

SELECT * FROM enrollments;