USE elearning_db;

DELIMITER $$

CREATE TRIGGER trg_courses_check_insert
BEFORE INSERT ON courses
FOR EACH ROW
BEGIN
    IF NEW.price < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Data integrity error: Course price cannot be negative.';
    END IF;

    IF NEW.rating IS NOT NULL AND (NEW.rating < 0.00 OR NEW.rating > 5.00) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Data integrity error: Course rating must be between 0.00 and 5.00.';
    END IF;
END$$

CREATE TRIGGER trg_courses_check_update
BEFORE UPDATE ON courses
FOR EACH ROW
BEGIN
    IF NEW.price < 0 THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Data integrity error: Course price cannot be negative.';
    END IF;

    IF NEW.rating IS NOT NULL AND (NEW.rating < 0.00 OR NEW.rating > 5.00) THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Data integrity error: Course rating must be between 0.00 and 5.00.';
    END IF;
END$$

DELIMITER ;