import psycopg2
import json

# PostgreSQL Connection
conn = psycopg2.connect(
    host="localhost",
    database="college",
    user="postgres",
    password="admin"
)

cursor = conn.cursor()

try:
    # Create Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_json (
            id SERIAL PRIMARY KEY,
            student_data JSONB
        );
    """)
    conn.commit()

    # Clear old records to avoid duplicates on reruns
    cursor.execute("TRUNCATE TABLE student_json RESTART IDENTITY;")
    conn.commit()

    # Read JSON File
    with open("students.json", "r") as file:
        students = json.load(file)

    # Insert JSON Objects
    for student in students:
        cursor.execute(
            "INSERT INTO student_json (student_data) VALUES (%s)",
            (json.dumps(student),)
        )

    conn.commit()
    print("JSON data inserted successfully.\n")

    # Display Complete JSON Records
    cursor.execute("SELECT student_data FROM student_json;")
    rows = cursor.fetchall()

    print("Complete JSON Records")
    print("-" * 50)

    for row in rows:
        print(row[0])

    # Extract Individual Fields
    print("\nStudent Details")
    print("-" * 50)

    cursor.execute("""
        SELECT
            student_data->>'id' AS StudentID,
            student_data->>'name' AS Name,
            student_data->>'department' AS Department,
            student_data->'marks'->>'Python' AS PythonMarks
        FROM student_json;
    """)

    for row in cursor.fetchall():
        print("ID:", row[0])
        print("Name:", row[1])
        print("Department:", row[2])
        print("Python Marks:", row[3])
        print()

    # Find Students Scoring More Than 85 in Python
    print("Students with Python Marks > 85")
    print("-" * 50)

    cursor.execute("""
        SELECT
            student_data->>'name',
            (student_data->'marks'->>'Python')::INT
        FROM student_json
        WHERE (student_data->'marks'->>'Python')::INT > 85;
    """)

    for row in cursor.fetchall():
        print(row)

    # Calculate Average Python Marks
    cursor.execute("""
        SELECT AVG((student_data->'marks'->>'Python')::INT)
        FROM student_json
        WHERE student_data->'marks'->>'Python' ~ '^[0-9]+$';
    """)

    avg = cursor.fetchone()[0]

    if avg is not None:
        print("\nAverage Python Marks =", round(avg, 2))
    else:
        print("\nAverage Python Marks = No valid marks found")

    # Update JSON Value
    cursor.execute("""
        UPDATE student_json
        SET student_data = jsonb_set(
            student_data,
            '{department}',
            '"AIML"'::JSONB
        )
        WHERE student_data->>'name' = 'Alice';
    """)

    conn.commit()
    print("\nDepartment updated successfully.")

    # Delete a Record
    cursor.execute("""
        DELETE FROM student_json
        WHERE student_data->>'name' = 'Charlie';
    """)

    conn.commit()
    print("Record deleted successfully.")

    # Display Updated Table
    print("\nUpdated Records")
    print("-" * 50)

    cursor.execute("""
        SELECT
            id,
            student_data->>'id',
            student_data->>'name',
            student_data->>'department'
        FROM student_json;
    """)

    for row in cursor.fetchall():
        print(
            "Table ID:", row[0],
            "| Student ID:", row[1],
            "| Name:", row[2],
            "| Department:", row[3]
        )

except (psycopg2.Error, OSError, json.JSONDecodeError, ValueError) as e:
    conn.rollback()
    print("Error:", e)

finally:
    cursor.close()
    conn.close()
    print("\nDatabase connection closed.")