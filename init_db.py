"""
Database initialization script.
This script drops existing tables, recreates them from the SQLAlchemy models,
and seeds them with questions and personality data.
"""
from main import create_app, db
from models.user import User
from models.submit import Submit
from models.questions import Question
from models.answers import Answer
from models.result import Result
from models.user_test_history import UserTestHistory
from models.personality_info import PersonalityInfo

# Data to seed
questions_list = [
    # E / I — Extraversion vs Introversion (1–18)
    {"q": "Q1", "txt": "អ្នកមានអារម្មណ៍ងាយស្រួលក្នុងការនិយាយនៅមុខមនុស្សចម្លែកជាច្រើន។", "dim": "E/I"},
    {"q": "Q2", "txt": "បន្ទាប់ពីសប្ដាហ៍វែង អ្នកចូលចិត្តចេញក្រៅជាមួយមិត្តភក្តិជាងនៅផ្ទះ។", "dim": "E/I"},
    {"q": "Q3", "txt": "អ្នកធម្មតាជាអ្នកដឹកនាំក្នុងការសន្ទនាក្រុម។", "dim": "E/I"},
    {"q": "Q4", "txt": "ការជួបមនុស្សថ្មីធ្វើឲ្យអ្នកមានថាមពល មិនមែនធ្វើឲ្យអ្នកនឿយហត់ទេ។", "dim": "E/I"},
    {"q": "Q5", "txt": "អ្នកមានបណ្តាញមិត្តភក្តិ និងអ្នកស្គាល់ជាច្រើន។", "dim": "E/I"},
    {"q": "Q6", "txt": "អ្នកចូលចិត្តបរិយាកាសរស់រវើក និងមមាញឹក។", "dim": "E/I"},
    {"q": "Q7", "txt": "អ្នកអាចបើកចិត្តនិយាយជាមួយមនុស្សដែលទើបជួបបានងាយ។", "dim": "E/I"},
    {"q": "Q8", "txt": "អ្នកគិតដោយនិយាយចែករំលែកជាមួយអ្នកដទៃ។", "dim": "E/I"},
    {"q": "Q9", "txt": "អ្នកត្រូវការពេលនៅឯកោស្ងប់ស្ងាត់ដើម្បីស្ដារថាមពលឡើងវិញ។", "dim": "E/I"},
    {"q": "Q10", "txt": "អ្នកចូលចិត្តផ្ញើសារ ឬអ៊ីមែលជាងហៅទូរស័ព្ទ។", "dim": "E/I"},
    {"q": "Q11", "txt": "អ្នកមានអារម្មណ៍ងាយស្រួលក្នុងការសន្ទនាជាម្នាក់មួយជាងក្នុងក្រុម។", "dim": "E/I"},
    {"q": "Q12", "txt": "អ្នកមានអារម្មណ៍ហត់នៅពេលនៅក្នុងពិធីជប់លៀង ឬកន្លែងមានមនុស្សច្រើន។", "dim": "E/I"},
    {"q": "Q13", "txt": "អ្នកគិតបានល្អបំផុតនៅពេលនៅឯកោ។", "dim": "E/I"},
    {"q": "Q14", "txt": "ការសន្ទនាទូទៅធ្វើឲ្យអ្នកនឿយ ហើយអ្នកចូលចិត្តការសន្ទនាដែលមានអត្ថន័យជ្រាលជ្រៅ។", "dim": "E/I"},
    {"q": "Q15", "txt": "អ្នកសង្កេតស្ថានភាពមុននឹងចូលរួម។", "dim": "E/I"},
    {"q": "Q16", "txt": "អ្នកចូលចិត្តនៅផ្ទះស្ងប់ស្ងាត់ជាងចេញទៅកន្លែងមានមនុស្សច្រើន។", "dim": "E/I"},
    {"q": "Q17", "txt": "អ្នកចូលចិត្តបង្ហាញខ្លួន ឬនិយាយនៅមុខអ្នកទស្សនា។", "dim": "E/I"},
    {"q": "Q18", "txt": "អ្នករក្សាគំនិត និងអារម្មណ៍ផ្ទាល់ខ្លួនជាឯកជន។", "dim": "E/I"},
    # S / N — Sensing vs Intuition (19–36)
    {"q": "Q19", "txt": "អ្នកជឿលើការពិត និងភស្តុតាងជាងអារម្មណ៍ខាងក្នុង។", "dim": "S/N"},
    {"q": "Q20", "txt": "អ្នកយកចិត្តទុកដាក់លម្អិតដែលអ្នកដទៃអាចមើលរំលង។", "dim": "S/N"},
    {"q": "Q21", "txt": "អ្នកចូលចិត្តការណែនាំជាជំហានៗនៅពេលរៀនអ្វីថ្មី។", "dim": "S/N"},
    {"q": "Q22", "txt": "អ្នកផ្តោតលើបច្ចុប្បន្នជាងអនាគត។", "dim": "S/N"},
    {"q": "Q23", "txt": "អ្នកចូលចិត្តវិធីដែលបានសាកល្បងរួចជាងវិធីថ្មីៗ។", "dim": "S/N"},
    {"q": "Q24", "txt": "អ្នកចងចាំព្រឹត្តិការណ៍ និងព័ត៌មានលម្អិតបានល្អ។", "dim": "S/N"},
    {"q": "Q25", "txt": "អ្នកចូលចិត្តដោះស្រាយបញ្ហាជាក់ស្តែងជាងបញ្ហាអរូបី។", "dim": "S/N"},
    {"q": "Q26", "txt": "អ្នកសង្កេតការផ្លាស់ប្តូរនៅជុំវិញបានលឿន។", "dim": "S/N"},
    {"q": "Q27", "txt": "អ្នកចូលចិត្តស្រមៃអំពីអនាគត និងអ្វីដែលមិនទាន់កើតឡើង។", "dim": "S/N"},
    {"q": "Q28", "txt": "អ្នកចាប់អារម្មណ៍លើគំនិតអរូបី និងទ្រឹស្តី។", "dim": "S/N"},
    {"q": "Q29", "txt": "អ្នកអានអត្ថន័យលាក់នៅក្រោយពាក្យ។", "dim": "S/N"},
    {"q": "Q30", "txt": "អ្នកឃើញលំនាំ និងការតភ្ជាប់រវាងគំនិតផ្សេងៗ។", "dim": "S/N"},
    {"q": "Q31", "txt": "អ្នករំភើបចិត្តជាមួយគំនិតថ្មីជាងការកែលម្អអ្វីចាស់។", "dim": "S/N"},
    {"q": "Q32", "txt": "អ្នកគិតពីរូបភាពធំជាងលម្អិតតូចៗ។", "dim": "S/N"},
    {"q": "Q33", "txt": "អ្នកចូលចិត្តគំនិតសាកល្បង និងសំណួរគំនិត។", "dim": "S/N"},
    {"q": "Q34", "txt": "អ្នកពឹងផ្អែកលើអារម្មណ៍ខាងក្នុងនៅពេលសម្រេចចិត្តសំខាន់ៗ។", "dim": "S/N"},
    {"q": "Q35", "txt": "អ្នកចូលចិត្តដំណោះស្រាយច្នៃប្រឌិតជាងដំណោះស្រាយធម្មតា។", "dim": "S/N"},
    {"q": "Q36", "txt": "អ្នកស្រមៃថាអ្វីៗអាចកាន់តែល្អជាងនេះ។", "dim": "S/N"},
    # T / F — Thinking vs Feeling (37–54)
    {"q": "Q37", "txt": "អ្នកប្រើហេតុផល និងការពិតនៅពេលសម្រេចចិត្ត។", "dim": "T/F"},
    {"q": "Q38", "txt": "អ្នកជឿថាការនិយាយត្រង់សំខាន់ជាងការពារអារម្មណ៍អ្នកដទៃ។", "dim": "T/F"},
    {"q": "Q39", "txt": "អ្នកអាចនៅតែមានភាពត្រឹមត្រូវក្នុងស្ថានភាពអារម្មណ៍។", "dim": "T/F"},
    {"q": "Q40", "txt": "អ្នកអនុវត្តយុត្តិធម៌ជាងមេត្តាករុណា។", "dim": "T/F"},
    {"q": "Q41", "txt": "អ្នកអាចផ្តល់មតិរិះគន់ដោយមិនបន្ថយពាក្យ។", "dim": "T/F"},
    {"q": "Q42", "txt": "អ្នកសម្រេចចិត្តដោយប្រើខួរក្បាលជាងបេះដូង។", "dim": "T/F"},
    {"q": "Q43", "txt": "អ្នកគោរពភាពសមស្របតាមហេតុផល។", "dim": "T/F"},
    {"q": "Q44", "txt": "អ្នកចូលចិត្តជជែកវែកញែកតាមហេតុផល។", "dim": "T/F"},
    {"q": "Q45", "txt": "អ្នកអាចដឹងថាមនុស្សជុំវិញមានអារម្មណ៍មិនល្អ។", "dim": "T/F"},
    {"q": "Q46", "txt": "ការរក្សាសន្តិភាពក្នុងទំនាក់ទំនងសំខាន់ណាស់សម្រាប់អ្នក។", "dim": "T/F"},
    {"q": "Q47", "txt": "អ្នកគិតពីអារម្មណ៍អ្នកដទៃមុនសម្រេចចិត្ត។", "dim": "T/F"},
    {"q": "Q48", "txt": "អ្នកមានអារម្មណ៍ចូលរួមជាមួយរឿងមនុស្សល្អធ្វើការល្អ។", "dim": "T/F"},
    {"q": "Q49", "txt": "អ្នកដាក់តម្រូវការអ្នកដទៃមុនខ្លួនឯង។", "dim": "T/F"},
    {"q": "Q50", "txt": "អ្នកពិបាកសម្រេចចិត្តបើវាធ្វើឲ្យអ្នកដែលអ្នកស្រលាញ់ឈឺចាប់។", "dim": "T/F"},
    {"q": "Q51", "txt": "អ្នកចូលចិត្តលើកទឹកចិត្តជាងរិះគន់។", "dim": "T/F"},
    {"q": "Q52", "txt": "អ្នកយល់អារម្មណ៍មនុស្សជុំវិញបានល្អ។", "dim": "T/F"},
    {"q": "Q53", "txt": "អ្នកជឿថាមេត្តាករុណាសំខាន់ដូចបញ្ញា។", "dim": "T/F"},
    {"q": "Q54", "txt": "អ្នកជៀសវាងការនិយាយពិតដើម្បីជៀសវាងជម្លោះ។", "dim": "T/F"},
    # J / P — Judging vs Perceiving (55–70)
    {"q": "Q55", "txt": "អ្នកចូលចិត្តមានផែនការលម្អិតមុនចាប់ផ្តើមការងារ។", "dim": "J/P"},
    {"q": "Q56", "txt": "អ្នកមានអារម្មណ៍តានតឹងពេលផែនការផ្លាស់ប្តូរភ្លាមៗ។", "dim": "J/P"},
    {"q": "Q57", "txt": "អ្នកបញ្ចប់ការងារមួយសិន មុនចាប់ផ្តើមអ្វីផ្សេង។", "dim": "J/P"},
    {"q": "Q58", "txt": "អ្នករក្សាកន្លែងធ្វើការ និងផ្ទះឲ្យស្អាតរៀបរយ។", "dim": "J/P"},
    {"q": "Q59", "txt": "អ្នកសរសេរបញ្ជីការងារ និងអនុវត្តតាមវា។", "dim": "J/P"},
    {"q": "Q60", "txt": "អ្នកចូលចិត្តសម្រេចចិត្តលឿនជាងទុកជម្រើសបើក។", "dim": "J/P"},
    {"q": "Q61", "txt": "អ្នកគោរពកាលកំណត់ និងមិនចោលការងារចុងក្រោយ។", "dim": "J/P"},
    {"q": "Q62", "txt": "អ្នកមានអារម្មណ៍ស្រួលក្រោយសម្រេចចិត្ត។", "dim": "J/P"},
    {"q": "Q63", "txt": "អ្នកចូលចិត្តធ្វើអ្វីដោយស្វ័យប្រវត្តិ និងបត់បែន។", "dim": "J/P"},
    {"q": "Q64", "txt": "អ្នកគិតថាកាលវិភាគតឹងរឹងគួរឲ្យធុញ។", "dim": "J/P"},
    {"q": "Q65", "txt": "អ្នកចូលចិត្តរក្សាជម្រើសបើក។", "dim": "J/P"},
    {"q": "Q66", "txt": "អ្នកធ្វើការល្អក្រោមសម្ពាធ។", "dim": "J/P"},
    {"q": "Q67", "txt": "អ្នកសាកល្បងវិធីជាច្រើនមុនសម្រេចចុងក្រោយ។", "dim": "J/P"},
    {"q": "Q68", "txt": "អ្នកអាចបត់បែនបានល្អពេលផែនការផ្លាស់ប្តូរ។", "dim": "J/P"},
    {"q": "Q69", "txt": "អ្នកចូលចិត្តភាពបត់បែនជាងផែនការរឹងមាំ។", "dim": "J/P"},
    {"q": "Q70", "txt": "អ្នកមានអារម្មណ៍រំភើបចំពោះការចាប់ផ្តើមថ្មី។", "dim": "J/P"}
]

personality_list = [
    ("INTJ", "The Architect", "Strategic, independent, and determined. INTJs are driven by their own original ideas and are natural perfectionists.", "Engineer\nScientist\nStrategist\nAnalyst"),
    ("INTP", "The Thinker", "Analytical, objective, and reserved. INTPs love logical analysis and are constantly exploring new ideas and theories.", "Programmer\nPhilosopher\nResearcher\nMathematician"),
    ("ENTJ", "The Commander", "Bold, imaginative, and strong-willed. ENTJs are natural-born leaders who find a way to achieve their goals.", "CEO\nLawyer\nManager\nPolitician"),
    ("ENTP", "The Debater", "Smart, curious, and love intellectual challenges. ENTPs enjoy playing devil's advocate and brainstorming new ideas.", "Entrepreneur\nConsultant\nInventor\nDebater"),
    ("INFJ", "The Advocate", "Quiet, idealistic, and principled. INFJs are the rarest type — deeply caring and driven by a vision for a better world.", "Counselor\nWriter\nPsychologist\nActivist"),
    ("INFP", "The Mediator", "Poetic, kind, and altruistic. INFPs are guided by their values and always looking for ways to make things better.", "Writer\nCounselor\nArtist\nMusician"),
    ("ENFJ", "The Protagonist", "Charismatic and empathetic natural leaders. ENFJs are passionate about helping others reach their potential.", "Teacher\nCoach\nDiplomat\nHR Manager"),
    ("ENFP", "The Campaigner", "Enthusiastic, creative, and sociable. ENFPs see life as full of possibilities and love connecting with people.", "Journalist\nActor\nMarketer\nLife Coach"),
    ("ISTJ", "The Logistician", "Practical, fact-minded, and reliable. ISTJs take responsibility seriously and are known for their integrity and dedication.", "Accountant\nAuditor\nManager\nMilitary Officer"),
    ("ISFJ", "The Defender", "Dedicated, warm, and protective. ISFJs are always ready to defend those they care about and work hard behind the scenes.", "Nurse\nTeacher\nSocial Worker\nLibrarian"),
    ("ESTJ", "The Executive", "Organized, honest, and dedicated. ESTJs represent tradition and order and are excellent at managing tasks and people.", "Manager\nJudge\nFinancial Officer\nPolice Officer"),
    ("ESFJ", "The Consul", "Caring, social, and popular. ESFJs are attentive to others' needs and work hard to maintain harmony in their environment.", "Teacher\nHealthcare Worker\nEvent Planner\nReceptionist"),
    ("ISTP", "The Virtuoso", "Bold, practical, and experimental. ISTPs love to explore with their hands and eyes — they thrive on action and mechanics.", "Mechanic\nEngineer\nForensic Scientist\nPilot"),
    ("ISFP", "The Adventurer", "Flexible, charming, and artistic. ISFPs are true artists who love expressing themselves through their work and surroundings.", "Artist\nMusician\nDesigner\nChef"),
    ("ESTP", "The Entrepreneur", "Smart, energetic, and perceptive. ESTPs are the life of the party and always looking for bold new ways to tackle challenges.", "Entrepreneur\nMarketer\nDetective\nSports Coach"),
    ("ESFP", "The Entertainer", "Spontaneous, energetic, and enthusiastic. ESFPs love life and people — they make everything more fun and exciting.", "Performer\nEvent Planner\nSales Rep\nFlight Attendant"),
]

if __name__ == '__main__':
    app = create_app()
    
    with app.app_context():
        # Drop all existing tables
        print("Dropping existing tables...")
        db.drop_all()
        
        # Create all tables from models
        print("Creating tables from models...")
        db.create_all()
        
        # Seed questions
        print("Seeding questions...")
        for item in questions_list:
            db.session.add(Question(
                question=item['q'],
                text=item['txt'],
                dimension=item['dim']
            ))
        db.session.commit()
        print(f"✓ Added {len(questions_list)} questions")
        
        # Seed personality types
        print("Seeding personality types...")
        for code, title, desc, jobs in personality_list:
            db.session.add(PersonalityInfo(
                code=code,
                title=title,
                description=desc,
                suitable_jobs=jobs
            ))
        db.session.commit()
        print(f"✓ Added {len(personality_list)} personality types")
        
        print("\nDatabase initialized successfully with all seed data!")
