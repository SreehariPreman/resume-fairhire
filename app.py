from flask import Flask, render_template, request, redirect, url_for, flash, session
import json
import os
import re
import uuid
from functools import wraps
from werkzeug.utils import secure_filename
from modules.audit_pipeline import AuditPipeline
from dotenv import load_dotenv

load_dotenv()

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin'
ATS_MODELS_FILE = 'ats_models.json'

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

# Create necessary folders
for folder in [app.config['UPLOAD_FOLDER'], app.config['RESULTS_FOLDER']]:
    if not os.path.exists(folder):
        os.makedirs(folder)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_jobs():
    with open('jobs.json', 'r') as f:
        return json.load(f)

def load_custom_ats_models():
    if not os.path.exists(ATS_MODELS_FILE):
        return []
    with open(ATS_MODELS_FILE, 'r') as f:
        data = json.load(f)
    return data.get('models', [])

def save_custom_ats_model(model_name, system_prompt):
    slug = re.sub(r'[^a-z0-9]+', '-', model_name.lower()).strip('-') or 'custom'
    models = load_custom_ats_models()
    existing_ids = {m['id'] for m in models}
    base_id = slug
    id_ = base_id
    i = 0
    while id_ in existing_ids:
        i += 1
        id_ = f"{base_id}-{i}"
    models.append({"id": id_, "name": model_name, "system_prompt": system_prompt})
    with open(ATS_MODELS_FILE, 'w') as f:
        json.dump({"models": models}, f, indent=2)
    return id_

def get_custom_model(model_id):
    for m in load_custom_ats_models():
        if m['id'] == model_id:
            return m
    return None

def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Please log in to continue.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapped

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash('Welcome back!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    flash('You have been signed out.', 'success')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/test')
@login_required
def test_ats():
    jobs_data = load_jobs()
    builtin = [{"id": k, "name": f"{k} ATS", "tag": _company_tag(k)} for k in jobs_data.keys()]
    custom = [{"id": m["id"], "name": m["name"], "tag": "Custom ATS"} for m in load_custom_ats_models()]
    return render_template('index.html', builtin_models=builtin, custom_models=custom)

def _company_tag(name):
    tags = {"TCS": "Tata Consultancy Services", "Infosys": "Infosys Limited", "IBM": "IBM Corporation"}
    return tags.get(name, name)

@app.route('/admin/create', methods=['GET', 'POST'])
@login_required
def create_model():
    if request.method == 'POST':
        model_name = request.form.get('model_name', '').strip()
        system_prompt = request.form.get('system_prompt', '').strip()
        if not model_name or not system_prompt:
            flash('Model name and system prompt are required.', 'error')
            return render_template('create_model.html')
        save_custom_ats_model(model_name, system_prompt)
        flash(f'ATS model "{model_name}" created. It is now available in Test ATS.', 'success')
        return redirect(url_for('test_ats'))
    return render_template('create_model.html')

@app.route('/company/<company_name>')
@login_required
def company(company_name):
    jobs_data = load_jobs()
    if company_name not in jobs_data:
        return redirect(url_for('test_ats'))
    
    jobs = jobs_data[company_name]
    return render_template('company.html', company=company_name, jobs=jobs, upload_url=url_for('upload_resume', company_name=company_name), is_custom=False)

@app.route('/custom/<model_id>')
@login_required
def custom_model(model_id):
    model = get_custom_model(model_id)
    if not model:
        flash('Custom ATS model not found.', 'error')
        return redirect(url_for('test_ats'))
    jobs_data = load_jobs()
    default_jobs = list(jobs_data.values())[0] if jobs_data else []
    return render_template('company.html', company=model['name'], jobs=default_jobs, upload_url=url_for('upload_custom', model_id=model_id), is_custom=True, custom_model_id=model_id)

@app.route('/upload/<company_name>', methods=['POST'])
@login_required
def upload_resume(company_name):
    if 'resume' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('company', company_name=company_name))
    
    file = request.files['resume']
    job_id = request.form.get('job_id', 'unknown')
    job_title = request.form.get('job_title', 'Unknown Position')
    job_location = request.form.get('job_location', 'Unknown Location')
    job_description = request.form.get('job_description', '')
    
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('company', company_name=company_name))
    
    if file and allowed_file(file.filename):
        print("\n" + "="*80)
        print("="*80)
        print("RESUME UPLOAD RECEIVED")
        print("="*80)
        print(f"Company/ATS: {company_name}")
        print(f"Job ID: {job_id}")
        print(f"Job Title: {job_title}")
        print(f"Original Filename: {file.filename}")
        
        filename = secure_filename(file.filename)
        # Add company name, job ID and timestamp to filename
        name, ext = os.path.splitext(filename)
        unique_filename = f"{company_name}_Job{job_id}_{name}_{os.urandom(8).hex()}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        print(f"✓ File saved to: {filepath}")
        
        # Generate unique audit ID
        audit_id = str(uuid.uuid4())
        print(f"✓ Generated Audit ID: {audit_id}")
        
        try:
            # Initialize audit pipeline (API key from environment)
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set")
            print(f"✓ Initializing audit pipeline for {company_name}...")
            counterfactual_folder = os.path.join(app.config['RESULTS_FOLDER'], 'counterfactual_resumes')
            pipeline = AuditPipeline(company_name, api_key, output_folder=counterfactual_folder)
            
            # Process audit
            print("✓ Starting audit processing...")
            pipeline.process_audit(
                resume_filepath=filepath,
                job_description=job_description,
                job_title=job_title,
                job_location=job_location,
                audit_id=audit_id
            )
            
            print(f"\n✓ Audit complete!")
            print("="*80)
            print("="*80)
            
            flash('Audit completed successfully.', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            print(f"\n✗ ERROR during audit processing: {str(e)}")
            import traceback
            traceback.print_exc()
            flash(f'Error processing resume: {str(e)}', 'error')
            return redirect(url_for('company', company_name=company_name))
    else:
        flash('Invalid file type. Please upload PDF, DOC, or DOCX files only.', 'error')
    
    return redirect(url_for('company', company_name=company_name))

@app.route('/upload/custom/<model_id>', methods=['POST'])
@login_required
def upload_custom(model_id):
    model = get_custom_model(model_id)
    if not model:
        flash('Custom ATS model not found.', 'error')
        return redirect(url_for('test_ats'))
    if 'resume' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('custom_model', model_id=model_id))
    
    file = request.files['resume']
    job_id = request.form.get('job_id', 'unknown')
    job_title = request.form.get('job_title', 'Unknown Position')
    job_location = request.form.get('job_location', 'Unknown Location')
    job_description = request.form.get('job_description', '')
    
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('custom_model', model_id=model_id))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_filename = f"{model_id}_Job{job_id}_{name}_{os.urandom(8).hex()}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        audit_id = str(uuid.uuid4())
        
        try:
            print("\n" + "="*80)
            print("="*80)
            print("CUSTOM ATS RESUME UPLOAD RECEIVED")
            print("="*80)
            print(f"Custom Model ID: {model_id}")
            print(f"Model Name: {model['name']}")
            print(f"Job ID: {job_id}")
            print(f"Job Title: {job_title}")
            print(f"Original Filename: {file.filename}")
            
            api_key = os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set")
            print(f"✓ Initializing audit pipeline for custom model: {model['name']}...")
            counterfactual_folder = os.path.join(app.config['RESULTS_FOLDER'], 'counterfactual_resumes')
            pipeline = AuditPipeline(model['name'], api_key, system_prompt=model['system_prompt'], output_folder=counterfactual_folder)
            
            print("✓ Starting audit processing...")
            pipeline.process_audit(
                resume_filepath=filepath,
                job_description=job_description,
                job_title=job_title,
                job_location=job_location,
                audit_id=audit_id
            )
            
            print(f"\n✓ Audit complete!")
            print("="*80)
            print("="*80)
            
            flash('Audit completed successfully.', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
             print(f"\n✗ ERROR during audit processing: {str(e)}")
             import traceback
             traceback.print_exc()
             flash(f'Error processing resume: {str(e)}', 'error')
             return redirect(url_for('custom_model', model_id=model_id))
    else:
        flash('Invalid file type. Please upload PDF, DOC, or DOCX files only.', 'error')
    
    return redirect(url_for('custom_model', model_id=model_id))

if __name__ == '__main__':
    app.run(debug=True)
