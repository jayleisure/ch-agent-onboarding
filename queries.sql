-- Three starter queries for the synthetic `onboarding_events` table created by load_sample_data.
-- Run them in the ClickHouse Cloud SQL console (or any ClickHouse client), one at a time.

-- 1) How many events and distinct users reached each step?
SELECT event,
       count()           AS events,
       uniqExact(user_id) AS users
FROM onboarding_events
GROUP BY event
ORDER BY users DESC;

-- 2) The activation funnel, using ClickHouse's windowFunnel (steps must happen in order, within 7 days).
--    `level` is the furthest step a user reached: 1 = signup ... 5 = returned_day2.
SELECT level, count() AS users
FROM (
    SELECT user_id,
           windowFunnel(604800)(ts,
               event = 'signup',
               event = 'service_created',
               event = 'data_loaded',
               event = 'first_query',
               event = 'returned_day2') AS level
    FROM onboarding_events
    GROUP BY user_id
)
GROUP BY level
ORDER BY level;

-- 3) A weekly signup cohort view: of the users who signed up each week, what share ran a first query?
SELECT toStartOfWeek(signup_ts)                         AS signup_week,
       count()                                          AS signups,
       countIf(first_query_ts > toDateTime(0))          AS activated,
       round(100 * activated / signups, 1)              AS pct_activated
FROM (
    SELECT user_id,
           minIf(ts, event = 'signup')      AS signup_ts,
           minIf(ts, event = 'first_query') AS first_query_ts
    FROM onboarding_events
    GROUP BY user_id
)
GROUP BY signup_week
ORDER BY signup_week;
