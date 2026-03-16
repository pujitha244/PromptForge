from database import DatabaseManager

def migrate_default_templates():
    """Migrate default templates to PostgreSQL database"""
    db_manager = DatabaseManager()
    
    default_templates = {
        'summarization': {
            'id': 'summarization',
            'name': 'Document Summarization',
            'category': 'Text Processing',
            'prompt': 'Summarize the following text in 2-3 sentences:\n\n{input}\n\nSummary:',
            'description': 'Summarizes long documents into concise summaries'
        },
        'classification': {
            'id': 'classification',
            'name': 'Text Classification',
            'category': 'Analysis',
            'prompt': 'Classify the following text into one of these categories [Positive, Negative, Neutral]:\n\n{input}\n\nClassification:',
            'description': 'Classifies text sentiment or category'
        },
        'qa': {
            'id': 'qa',
            'name': 'Question Answering',
            'category': 'Information Extraction',
            'prompt': 'Answer the following question based on the given context:\n\nContext: {input}\n\nQuestion: {question}\n\nAnswer:',
            'description': 'Answers questions based on provided context'
        },
        'rewrite': {
            'id': 'rewrite',
            'name': 'Text Rewriting',
            'category': 'Text Processing',
            'prompt': 'Rewrite the following text to be more professional and clear:\n\n{input}\n\nRewritten version:',
            'description': 'Rewrites text for clarity and professionalism'
        },
        'translation': {
            'id': 'translation',
            'name': 'Language Translation',
            'category': 'Language',
            'prompt': 'Translate the following text to {target_language}:\n\n{input}\n\nTranslation:',
            'description': 'Translates text between languages'
        }
    }
    
    # Initialize database
    db_manager.init_db()
    
    # Migrate templates
    for template_id, template in default_templates.items():
        if not db_manager.get_template(template_id):
            db_manager.create_template(template)
            print(f"Migrated template: {template['name']}")
        else:
            print(f"Template already exists: {template['name']}")

if __name__ == "__main__":
    migrate_default_templates()