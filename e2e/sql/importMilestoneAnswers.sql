-- This script creates 7 additional children with milestone answer sessions
-- It should be run after importBaseMetadata.sql

-- Create 7 children with different ages
-- Child 1: 3 months old
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1001, 3, 'Emma Johnson',
        CAST(strftime('%Y', date('now', 'start of month', '-3 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-3 months')) AS INTEGER),
        false, '#ffcdd2');

-- Child 2: 8 months old
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1002, 3, 'Liam Smith',
        CAST(strftime('%Y', date('now', 'start of month', '-8 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-8 months')) AS INTEGER),
        false, '#bbdefb');

-- Child 3: 12 months old (1 year)
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1003, 3, 'Olivia Brown',
        CAST(strftime('%Y', date('now', 'start of month', '-12 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-12 months')) AS INTEGER),
        false, '#c8e6c9');

-- Child 4: 18 months old (1.5 years)
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1004, 4, 'Noah Davis',
        CAST(strftime('%Y', date('now', 'start of month', '-18 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-18 months')) AS INTEGER),
        false, '#fff9c4');

-- Child 5: 24 months old (2 years)
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1005, 4, 'Ava Wilson',
        CAST(strftime('%Y', date('now', 'start of month', '-24 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-24 months')) AS INTEGER),
        false, '#e1bee7');

-- Child 6: 30 months old (2.5 years)
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1006, 5, 'Ethan Miller',
        CAST(strftime('%Y', date('now', 'start of month', '-30 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-30 months')) AS INTEGER),
        false, '#b2dfdb');

-- Child 7: 36 months old (3 years)
INSERT INTO child (id, user_id, name, birth_year, birth_month, has_image, color)
VALUES (1007, 5, 'Sophia Taylor',
        CAST(strftime('%Y', date('now', 'start of month', '-36 months')) AS INTEGER),
        CAST(strftime('%m', date('now', 'start of month', '-36 months')) AS INTEGER),
        false, '#ffccbc');


-- Create milestone answer sessions for each child
-- Each child will have 1-2 sessions

-- Child 1 (Emma) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1002, 1001, 3, datetime('now', '-1 day'), datetime('now', '-12 hours'), true, false, 'not_suspicious', true);

-- Child 2 (Liam) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1003, 1002, 3, '2025-02-04 11:42:49', '2025-02-04 23:42:49', true, false, 'not_suspicious', true);

-- Child 2 (Liam) - Session 2 (older & contains suspicious answers)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1004, 1002, 3, '2025-01-04 11:42:49', '2025-01-04 23:42:49', true, false, 'suspicious', true);

-- Child 3 (Olivia) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1005, 1003, 3, '2025-02-04 11:42:49', '2025-02-04 23:42:49', false, false, 'not_suspicious', true);

-- Child 3 (Olivia) - Session 2 (older)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1006, 1003, 3, '2025-01-04 11:42:49', '2025-01-04 23:42:49', true, false, 'not_suspicious', true);

-- Child 4 (Noah) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1007, 1004, 4, '2025-02-04 11:42:49', '2025-02-04 23:42:49', true, false, 'not_suspicious', true);

-- Child 6 (Ethan) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1010, 1006, 5, '2025-02-04 11:42:49', '2025-02-04 23:42:49', false, false, 'not_suspicious', true);

-- Child 7 (Sophia) - Session 1 (recent)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1011, 1007, 5, '2025-02-04 11:42:49', '2025-02-04 23:42:49', false, false, 'not_suspicious', true);

-- Child 7 (Sophia) - Session 2 (older)
INSERT INTO milestoneanswersession (id, child_id, user_id, created_at, completed_at, expired, included_in_statistics, suspicious_state, completed)
VALUES (1012, 1007, 5, '2025-01-04 11:42:49', '2025-01-04 23:42:49', true, false, 'not_suspicious', true);

-- Now add milestone answers for each session
-- Using milestone IDs 1000-1009 from importBaseMetadata.sql

-- Child 1 (Emma) - 3 months old - Session 1 (1002)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1001, 1000, 0); -- Recognizing Colors (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1002, 1000, 0); -- Recognizing Letters (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1003, 1000, 0); -- Recognizing Digits (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1004, 1000, 0); -- Recognizing Words (not yet)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1005, 1001, 2); -- Moving to Music (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1008, 1001, 0); -- Following Dance Instructions (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1002, (SELECT child_id FROM milestoneanswersession WHERE id = 1002), 1009, 1001, 0); -- Creating Dance Patterns (not yet)

-- Child 2 (Liam) - 8 months old - Session 1 (1003)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1001, 1000, 2); -- Recognizing Colors (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1004, 1000, 0); -- Recognizing Words (not yet)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1008, 1001, 0); -- Following Dance Instructions (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1003, (SELECT child_id FROM milestoneanswersession WHERE id = 1003), 1009, 1001, 0); -- Creating Dance Patterns (not yet)

-- Child 2 (Liam) - 8 months old - Session 2 (1004) - older session with suspicious answers
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1000, 1000, 3); -- Recognizing Shapes (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1001, 1000, 3); -- Recognizing Colors (beginning)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1002, 1000, 3); -- Recognizing Letters (not yet)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1005, 1001, 3); -- Moving to Music (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1006, 1001, 3); -- Clapping Hands (beginning)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1004, (SELECT child_id FROM milestoneanswersession WHERE id = 1004), 1009, 1001, 3); -- Creating Dance Patterns (not yet)

-- Child 3 (Olivia) - 12 months old - Session 1 (1005)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1004, 1000, 0); -- Recognizing Words (not yet)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1006, 1001, 3); -- Clapping Hands (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1005, (SELECT child_id FROM milestoneanswersession WHERE id = 1005), 1009, 1001, 0); -- Creating Dance Patterns (not yet)

-- Child 3 (Olivia) - 12 months old - Session 2 (1006) - older session
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1000, 1000, 2); -- Recognizing Shapes (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1002, 1000, 1); -- Recognizing Letters (beginning)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1003, 1000, 0); -- Recognizing Digits (not yet)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1004, 1000, 0); -- Recognizing Words (not yet)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1006, 1001, 2); -- Clapping Hands (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1007, 1001, 1); -- Simple Dance Moves (beginning)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1006, (SELECT child_id FROM milestoneanswersession WHERE id = 1006), 1008, 1001, 0); -- Following Dance Instructions (not yet)

-- Child 4 (Noah) - 18 months old - Session 1 (1007)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1002, 1000, 3); -- Recognizing Letters (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1003, 1000, 2); -- Recognizing Digits (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1004, 1000, 1); -- Recognizing Words (beginning)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1006, 1001, 3); -- Clapping Hands (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1007, 1001, 3); -- Simple Dance Moves (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1008, 1001, 2); -- Following Dance Instructions (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1007, (SELECT child_id FROM milestoneanswersession WHERE id = 1007), 1009, 1001, 1); -- Creating Dance Patterns (beginning)

-- Child 5 (Ava) - 24 months old - Session 1 (1008)
-- (rounds 1008 and 1009 are not created above, so their answers belong to no round in this data)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1002, 1000, 3); -- Recognizing Letters (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1003, 1000, 3); -- Recognizing Digits (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1004, 1000, 2); -- Recognizing Words (sometimes)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1006, 1001, 3); -- Clapping Hands (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1007, 1001, 3); -- Simple Dance Moves (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1008, 1001, 3); -- Following Dance Instructions (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1008, 1005, 1009, 1001, 2); -- Creating Dance Patterns (sometimes)

-- Child 5 (Ava) - 24 months old - Session 2 (1009) - older session
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1002, 1000, 2); -- Recognizing Letters (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1003, 1000, 2); -- Recognizing Digits (sometimes)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1004, 1000, 1); -- Recognizing Words (beginning)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1006, 1001, 3); -- Clapping Hands (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1009, 1005, 1009, 1001, 1); -- Creating Dance Patterns (beginning)

-- Child 6 (Ethan) - 30 months old - Session 1 (1010)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1002, 1000, 3); -- Recognizing Letters (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1003, 1000, 3); -- Recognizing Digits (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1004, 1000, 3); -- Recognizing Words (fully achieved)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1008, 1001, 3); -- Following Dance Instructions (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1010, (SELECT child_id FROM milestoneanswersession WHERE id = 1010), 1009, 1001, 3); -- Creating Dance Patterns (fully achieved)

-- Child 7 (Sophia) - 36 months old - Session 1 (1011)
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1004, 1000, 3); -- Recognizing Words (fully achieved)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1006, 1001, 3); -- Clapping Hands (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1007, 1001, 3); -- Simple Dance Moves (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1011, (SELECT child_id FROM milestoneanswersession WHERE id = 1011), 1009, 1001, 3); -- Creating Dance Patterns (fully achieved)

-- Child 7 (Sophia) - 36 months old - Session 2 (1012) - older session
-- Reading Text milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1000, 1000, 3); -- Recognizing Shapes (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1001, 1000, 3); -- Recognizing Colors (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1002, 1000, 3); -- Recognizing Letters (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1004, 1000, 2); -- Recognizing Words (sometimes)

-- Dancing Skills milestones
INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1005, 1001, 3); -- Moving to Music (fully achieved)

INSERT INTO milestoneanswer (answer_session_id, child_id, milestone_id, milestone_group_id, answer)
VALUES (1012, (SELECT child_id FROM milestoneanswersession WHERE id = 1012), 1009, 1001, 2); -- Creating Dance Patterns (sometimes)
