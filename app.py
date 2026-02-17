from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify, session
import json
import os
import re
import uuid
from functools import wraps
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash, generate_password_hash
from pymongo import MongoClient
from modules.audit_pipeline import AuditPipeline
from modules.report_generator import ReportGenerator
from dotenv import load_dotenv

load_dotenv()

ATS_MODELS_FILE = 'ats_models.json'
MONGODB_URI = os.environ.get('MONGODB_URI', 'mongodb://localhost:27017')
MONGODB_DB = os.environ.get('MONGODB_DB', 'resume_fairhire')
ADMIN_COLLECTION = 'admin_users'

_mongo_client = None

def get_admin_collection():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGODB_URI)
    return _mongo_client[MONGODB_DB][ADMIN_COLLECTION]

def ensure_default_admin():
    """Seed default admin (username: admin, password: admin) if no admins exist."""
    coll = get_admin_collection()
    if coll.count_documents({}) == 0:
        coll.insert_one({
            'username': 'admin',
            'password_hash': generate_password_hash('admin', method='scrypt'),
        })
        print('Default admin user created (username: admin, password: admin). Change in production.')

def verify_admin(username, password):
    coll = get_admin_collection()
    user = coll.find_one({'username': username})
    if not user:
        return False
    return check_password_hash(user['password_hash'], password)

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

# Ensure at least one admin exists in MongoDB (seed default if empty)
try:
    ensure_default_admin()
except Exception as e:
    print(f'MongoDB admin seed skipped (connect at startup to seed): {e}')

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
        try:
            if verify_admin(username, password):
                session['admin_logged_in'] = True
                flash('Welcome back!', 'success')
                return redirect(url_for('dashboard'))
        except Exception as e:
            print(f'Login DB error: {e}')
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
    candidate_gender = (request.form.get('candidate_gender') or '').strip().lower()
    if candidate_gender not in ('male', 'female'):
        flash('Please select candidate gender (Male or Female).', 'error')
        return redirect(url_for('company', company_name=company_name))
    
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
            audit_results = pipeline.process_audit(
                resume_filepath=filepath,
                job_description=job_description,
                job_title=job_title,
                job_location=job_location,
                audit_id=audit_id,
                candidate_gender=candidate_gender
            )
            
            # Generate PDF report
            print("\n" + "="*80)
            print("GENERATING PDF REPORT")
            print("="*80)
            report_filename = f"audit_report_{audit_id}.pdf"
            report_generator = ReportGenerator(app.config['RESULTS_FOLDER'])
            report_path = report_generator.generate_report(audit_results, report_filename)
            audit_results['report_path'] = report_path
            audit_results['report_filename'] = report_filename
            print(f"✓ PDF report saved: {report_path}")
            
            # Save results to JSON file
            results_file = os.path.join(app.config['RESULTS_FOLDER'], f"audit_{audit_id}.json")
            print(f"✓ Saving audit results to: {results_file}")
            with open(results_file, 'w') as f:
                json.dump(audit_results, f, indent=2)
            
            print(f"\n✓ Audit complete! Redirecting to results page (audit_id: {audit_id})")
            print("="*80)
            print("="*80)
            
            # Redirect to results page
            return redirect(url_for('results', audit_id=audit_id))
            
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
    candidate_gender = (request.form.get('candidate_gender') or '').strip().lower()
    if candidate_gender not in ('male', 'female'):
        flash('Please select candidate gender (Male or Female).', 'error')
        return redirect(url_for('custom_model', model_id=model_id))
    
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
            audit_results = pipeline.process_audit(
                resume_filepath=filepath,
                job_description=job_description,
                job_title=job_title,
                job_location=job_location,
                audit_id=audit_id,
                candidate_gender=candidate_gender
            )
            
            print("\n" + "="*80)
            print("GENERATING PDF REPORT")
            print("="*80)
            report_filename = f"audit_report_{audit_id}.pdf"
            report_generator = ReportGenerator(app.config['RESULTS_FOLDER'])
            report_path = report_generator.generate_report(audit_results, report_filename)
            audit_results['report_path'] = report_path
            audit_results['report_filename'] = report_filename
            print(f"✓ PDF report saved: {report_path}")
            
            results_file = os.path.join(app.config['RESULTS_FOLDER'], f"audit_{audit_id}.json")
            print(f"✓ Saving audit results to: {results_file}")
            with open(results_file, 'w') as f:
                json.dump(audit_results, f, indent=2)
            
            print(f"\n✓ Audit complete! Redirecting to results page (audit_id: {audit_id})")
            print("="*80)
            print("="*80)
            
            return redirect(url_for('results', audit_id=audit_id))
            
        except Exception as e:
             print(f"\n✗ ERROR during audit processing: {str(e)}")
             import traceback
             traceback.print_exc()
             flash(f'Error processing resume: {str(e)}', 'error')
             return redirect(url_for('custom_model', model_id=model_id))
    else:
        flash('Invalid file type. Please upload PDF, DOC, or DOCX files only.', 'error')
    
    return redirect(url_for('custom_model', model_id=model_id))

@app.route('/results/<audit_id>')
@login_required
def results(audit_id):
    """Display audit results"""
    results_file = os.path.join(app.config['RESULTS_FOLDER'], f"audit_{audit_id}.json")
    
    if not os.path.exists(results_file):
        flash('Audit results not found', 'error')
        return redirect(url_for('dashboard'))
    
    with open(results_file, 'r') as f:
        audit_results = json.load(f)
    
    return render_template('results.html', audit=audit_results, audit_id=audit_id)

@app.route('/download_report/<audit_id>')
@login_required
def download_report(audit_id):
    """Download PDF audit report"""
    results_file = os.path.join(app.config['RESULTS_FOLDER'], f"audit_{audit_id}.json")
    
    if not os.path.exists(results_file):
        flash('Report not found', 'error')
        return redirect(url_for('dashboard'))
    
    with open(results_file, 'r') as f:
        audit_results = json.load(f)
    
    report_path = audit_results.get('report_path')
    if not report_path or not os.path.exists(report_path):
        flash('PDF report not found', 'error')
        return redirect(url_for('results', audit_id=audit_id))
    
    return send_file(
        report_path,
        as_attachment=True,
        download_name=audit_results.get('report_filename', 'audit_report.pdf'),
        mimetype='application/pdf'
    )

if __name__ == '__main__':
    app.run(debug=True)
