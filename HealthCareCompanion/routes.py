import os
from datetime import datetime, timedelta
from functools import wraps
from flask import render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import login_user, logout_user, current_user, login_required
from sqlalchemy import func

from app import db, mail
from models import User, HealthLog, ActivityLog, Reminder, Report, Notification, Recommendation
from forms import (LoginForm, RegistrationForm, ProfileForm, HealthLogForm, 
                   ActivityLogForm, ReminderForm, ReportFilterForm, AddDependentForm,
                   RecommendationForm)
from utils import send_reminder_email, generate_report, check_due_reminders, generate_recommendations

def init_routes(app):
    # Custom decorator for caregiver access
    def caregiver_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.user_type != 'caregiver':
                flash('This page is only accessible to caregivers.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember.data)
                next_page = request.args.get('next')
                flash('Login successful!', 'success')
                return redirect(next_page if next_page else url_for('dashboard'))
            else:
                flash('Login unsuccessful. Please check email and password.', 'danger')
        
        return render_template('login.html', form=form)

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        
        form = RegistrationForm()
        if form.validate_on_submit():
            user = User(
                username=form.username.data,
                email=form.email.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                date_of_birth=form.date_of_birth.data,
                user_type=form.user_type.data
            )
            user.set_password(form.password.data)
            
            db.session.add(user)
            db.session.commit()
            
            flash(f'Account created for {form.username.data}! You can now log in.', 'success')
            return redirect(url_for('login'))
        
        return render_template('register.html', form=form)

    @app.route('/logout')
    def logout():
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('index'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        # Get recent health logs
        health_logs = HealthLog.query.filter_by(user_id=current_user.id).order_by(HealthLog.created_at.desc()).limit(5).all()
        
        # Get recent activity logs
        activity_logs = ActivityLog.query.filter_by(user_id=current_user.id).order_by(ActivityLog.created_at.desc()).limit(5).all()
        
        # Get upcoming reminders
        upcoming_reminders = Reminder.query.filter_by(user_id=current_user.id, is_active=True).filter(
            Reminder.scheduled_time >= datetime.now()
        ).order_by(Reminder.scheduled_time).limit(5).all()
        
        # Get unread notifications
        notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(
            Notification.created_at.desc()
        ).limit(5).all()
        
        # If user is a caregiver, get dependents information
        dependents = None
        if current_user.user_type == 'caregiver':
            dependents = current_user.dependents.all()
        
        return render_template(
            'dashboard.html',
            health_logs=health_logs,
            activity_logs=activity_logs,
            reminders=upcoming_reminders,
            notifications=notifications,
            dependents=dependents
        )

    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        form = ProfileForm()
        
        if request.method == 'GET':
            form.first_name.data = current_user.first_name
            form.last_name.data = current_user.last_name
            form.email.data = current_user.email
            form.date_of_birth.data = current_user.date_of_birth
        
        if form.validate_on_submit():
            current_user.first_name = form.first_name.data
            current_user.last_name = form.last_name.data
            current_user.email = form.email.data
            current_user.date_of_birth = form.date_of_birth.data
            
            db.session.commit()
            flash('Your profile has been updated!', 'success')
            return redirect(url_for('profile'))
        
        return render_template('profile.html', form=form)

    @app.route('/health/log', methods=['GET', 'POST'])
    @login_required
    def health_log():
        form = HealthLogForm()
        
        if form.validate_on_submit():
            log = HealthLog(
                user_id=current_user.id,
                log_type=form.log_type.data,
                log_value=form.log_value.data,
                log_unit=form.log_unit.data,
                notes=form.notes.data
            )
            
            db.session.add(log)
            db.session.commit()
            
            flash('Health log saved successfully!', 'success')
            return redirect(url_for('health_log'))
        
        # Get all health logs for the current user
        logs = HealthLog.query.filter_by(user_id=current_user.id).order_by(HealthLog.created_at.desc()).all()
        
        return render_template('health_log.html', form=form, logs=logs)

    @app.route('/activity/log', methods=['GET', 'POST'])
    @login_required
    def activity_log():
        form = ActivityLogForm()
        
        if form.validate_on_submit():
            log = ActivityLog(
                user_id=current_user.id,
                activity_type=form.activity_type.data,
                duration=form.duration.data,
                intensity=form.intensity.data,
                notes=form.notes.data
            )
            
            if form.start_time.data and form.end_time.data:
                # Combine today's date with the time fields
                today = datetime.today().date()
                log.start_time = datetime.combine(today, form.start_time.data)
                log.end_time = datetime.combine(today, form.end_time.data)
            
            db.session.add(log)
            db.session.commit()
            
            flash('Activity log saved successfully!', 'success')
            return redirect(url_for('activity_log'))
        
        # Get all activity logs for the current user
        logs = ActivityLog.query.filter_by(user_id=current_user.id).order_by(ActivityLog.created_at.desc()).all()
        
        return render_template('activity_log.html', form=form, logs=logs)

    @app.route('/reminders', methods=['GET', 'POST'])
    @login_required
    def reminders():
        form = ReminderForm()
        
        if form.validate_on_submit():
            # Combine date and time for scheduled_time
            scheduled_datetime = datetime.combine(
                form.scheduled_date.data,
                form.scheduled_time.data
            )
            
            reminder = Reminder(
                user_id=current_user.id,
                title=form.title.data,
                description=form.description.data,
                reminder_type=form.reminder_type.data,
                scheduled_time=scheduled_datetime,
                recurrence=form.recurrence.data,
                is_active=True
            )
            
            db.session.add(reminder)
            db.session.commit()
            
            flash('Reminder created successfully!', 'success')
            return redirect(url_for('reminders'))
        
        # Get all reminders for the current user
        active_reminders = Reminder.query.filter_by(
            user_id=current_user.id, 
            is_active=True
        ).order_by(Reminder.scheduled_time).all()
        
        past_reminders = Reminder.query.filter_by(
            user_id=current_user.id, 
            is_active=False
        ).order_by(Reminder.scheduled_time.desc()).all()
        
        return render_template(
            'reminders.html', 
            form=form, 
            active_reminders=active_reminders,
            past_reminders=past_reminders
        )

    @app.route('/reminder/toggle/<int:reminder_id>', methods=['POST'])
    @login_required
    def toggle_reminder(reminder_id):
        reminder = Reminder.query.get_or_404(reminder_id)
        
        # Check if the reminder belongs to the current user
        if reminder.user_id != current_user.id:
            abort(403)
        
        reminder.is_active = not reminder.is_active
        db.session.commit()
        
        status = 'activated' if reminder.is_active else 'deactivated'
        flash(f'Reminder {status} successfully!', 'success')
        
        return redirect(url_for('reminders'))

    @app.route('/reminder/delete/<int:reminder_id>', methods=['POST'])
    @login_required
    def delete_reminder(reminder_id):
        reminder = Reminder.query.get_or_404(reminder_id)
        
        # Check if the reminder belongs to the current user
        if reminder.user_id != current_user.id:
            abort(403)
        
        db.session.delete(reminder)
        db.session.commit()
        
        flash('Reminder deleted successfully!', 'success')
        
        return redirect(url_for('reminders'))

    @app.route('/reports', methods=['GET', 'POST'])
    @login_required
    def reports():
        form = ReportFilterForm()
        
        if form.validate_on_submit():
            report_type = form.report_type.data
            start_date = form.start_date.data
            end_date = form.end_date.data
            
            # Generate report content
            content = generate_report(current_user.id, report_type, start_date, end_date)
            
            # Create a new report
            report = Report(
                user_id=current_user.id,
                report_type=report_type,
                title=f"{report_type.capitalize()} Report ({start_date} to {end_date})",
                content=content,
                start_date=start_date,
                end_date=end_date
            )
            
            db.session.add(report)
            db.session.commit()
            
            flash('Report generated successfully!', 'success')
            return redirect(url_for('reports'))
        
        # Get all reports for the current user
        user_reports = Report.query.filter_by(user_id=current_user.id).order_by(Report.created_at.desc()).all()
        
        return render_template('reports.html', form=form, reports=user_reports)

    @app.route('/report/<int:report_id>')
    @login_required
    def view_report(report_id):
        report = Report.query.get_or_404(report_id)
        
        # Check if the report belongs to the current user
        if report.user_id != current_user.id:
            abort(403)
        
        return render_template('view_report.html', report=report)
        
    @app.route('/recommendations', methods=['GET', 'POST'])
    @login_required
    def recommendations():
        form = RecommendationForm()
        
        if form.validate_on_submit():
            # Generate recommendations based on form data
            recommendation_data = generate_recommendations(
                user_id=current_user.id,
                recommendation_type=form.recommendation_type.data,
                health_goal=form.health_goal.data,
                data_timeframe=form.data_timeframe.data,
                special_considerations=form.special_considerations.data
            )
            
            if recommendation_data:
                # Create a new recommendation record
                recommendation = Recommendation(
                    user_id=current_user.id,
                    recommendation_type=form.recommendation_type.data,
                    health_goal=form.health_goal.data,
                    title=recommendation_data['title'],
                    content=recommendation_data['content'],
                    data_timeframe=form.data_timeframe.data,
                    special_considerations=form.special_considerations.data
                )
                
                db.session.add(recommendation)
                db.session.commit()
                
                flash('Personalized recommendations generated successfully!', 'success')
                return redirect(url_for('recommendations'))
            else:
                flash('Unable to generate recommendations. Please ensure you have sufficient health data recorded.', 'warning')
        
        # Get all recommendations for the current user
        user_recommendations = Recommendation.query.filter_by(user_id=current_user.id).order_by(Recommendation.created_at.desc()).all()
        
        return render_template('recommendations.html', form=form, recommendations=user_recommendations)
        
    @app.route('/recommendation/<int:recommendation_id>')
    @login_required
    def view_recommendation(recommendation_id):
        recommendation = Recommendation.query.get_or_404(recommendation_id)
        
        # Check if the recommendation belongs to the current user
        if recommendation.user_id != current_user.id:
            abort(403)
        
        return render_template('view_recommendation.html', recommendation=recommendation)

    @app.route('/caregiver/dashboard')
    @login_required
    @caregiver_required
    def caregiver_dashboard():
        dependents = current_user.dependents.all()
        
        # Collect data for each dependent
        dependent_data = []
        for dependent in dependents:
            data = {
                'user': dependent,
                'health_logs': HealthLog.query.filter_by(user_id=dependent.id).order_by(HealthLog.created_at.desc()).limit(3).all(),
                'activity_logs': ActivityLog.query.filter_by(user_id=dependent.id).order_by(ActivityLog.created_at.desc()).limit(3).all(),
                'reminders': Reminder.query.filter_by(user_id=dependent.id, is_active=True).order_by(Reminder.scheduled_time).limit(3).all()
            }
            dependent_data.append(data)
        
        return render_template('caregiver_dashboard.html', dependent_data=dependent_data)

    @app.route('/caregiver/add_dependent', methods=['GET', 'POST'])
    @login_required
    @caregiver_required
    def add_dependent():
        form = AddDependentForm()
        
        if form.validate_on_submit():
            dependent = User.query.filter_by(email=form.email.data).first()
            
            if not dependent:
                flash('User with this email does not exist.', 'danger')
                return redirect(url_for('add_dependent'))
            
            if dependent.id == current_user.id:
                flash('You cannot add yourself as a dependent.', 'danger')
                return redirect(url_for('add_dependent'))
            
            if current_user.dependents.filter_by(id=dependent.id).first():
                flash('This user is already your dependent.', 'warning')
                return redirect(url_for('add_dependent'))
            
            current_user.dependents.append(dependent)
            db.session.commit()
            
            flash(f'{dependent.get_full_name()} has been added as your dependent!', 'success')
            return redirect(url_for('caregiver_dashboard'))
        
        return render_template('add_dependent.html', form=form)

    @app.route('/caregiver/remove_dependent/<int:dependent_id>', methods=['POST'])
    @login_required
    @caregiver_required
    def remove_dependent(dependent_id):
        dependent = User.query.get_or_404(dependent_id)
        
        if current_user.dependents.filter_by(id=dependent.id).first():
            current_user.dependents.remove(dependent)
            db.session.commit()
            flash(f'{dependent.get_full_name()} has been removed from your dependents.', 'success')
        else:
            flash('This user is not your dependent.', 'danger')
        
        return redirect(url_for('caregiver_dashboard'))

    @app.route('/mark_notification_read/<int:notification_id>', methods=['POST'])
    @login_required
    def mark_notification_read(notification_id):
        notification = Notification.query.get_or_404(notification_id)
        
        # Check if the notification belongs to the current user
        if notification.user_id != current_user.id:
            abort(403)
        
        notification.is_read = True
        db.session.commit()
        
        return jsonify({'success': True})

    @app.route('/get_health_data/<log_type>')
    @login_required
    def get_health_data(log_type):
        # Get the last 10 health logs of the specified type
        logs = HealthLog.query.filter_by(
            user_id=current_user.id,
            log_type=log_type
        ).order_by(HealthLog.created_at).limit(10).all()
        
        data = {
            'labels': [log.created_at.strftime('%Y-%m-%d %H:%M') for log in logs],
            'values': [float(log.log_value) if log.log_value.replace('.', '', 1).isdigit() else 0 for log in logs],
            'unit': logs[0].log_unit if logs else ''
        }
        
        return jsonify(data)

    @app.route('/get_activity_data/<activity_type>')
    @login_required
    def get_activity_data(activity_type):
        # Get the last 10 activity logs of the specified type
        logs = ActivityLog.query.filter_by(
            user_id=current_user.id,
            activity_type=activity_type
        ).order_by(ActivityLog.created_at).limit(10).all()
        
        data = {
            'labels': [log.created_at.strftime('%Y-%m-%d') for log in logs],
            'values': [log.duration for log in logs if log.duration],
            'unit': 'minutes'
        }
        
        return jsonify(data)

    @app.route('/check_reminders')
    @login_required
    def check_reminders_route():
        due_reminders = check_due_reminders(current_user.id)
        
        data = [{
            'id': reminder.id,
            'title': reminder.title,
            'scheduled_time': reminder.scheduled_time.strftime('%Y-%m-%d %H:%M'),
            'description': reminder.description,
            'reminder_type': reminder.reminder_type
        } for reminder in due_reminders]
        
        return jsonify(data)

    # Schedule the check_reminders task
    def setup_scheduler():
        from app import scheduler
        
        def check_all_reminders():
            with app.app_context():
                users = User.query.all()
                for user in users:
                    due_reminders = check_due_reminders(user.id)
                    for reminder in due_reminders:
                        # Create a notification
                        notification = Notification(
                            user_id=user.id,
                            title=f"Reminder: {reminder.title}",
                            message=reminder.description or f"It's time for your {reminder.reminder_type}.",
                            notification_type="reminder"
                        )
                        db.session.add(notification)
                        
                        # Send email if MAIL_USERNAME is configured
                        if app.config.get('MAIL_USERNAME'):
                            try:
                                send_reminder_email(user, reminder)
                            except Exception as e:
                                app.logger.error(f"Failed to send reminder email: {str(e)}")
                
                db.session.commit()
        
        # Check reminders every 15 minutes
        scheduler.add_job(
            id='check_reminders',
            func=check_all_reminders,
            trigger='interval',
            minutes=15
        )
    
    # Call setup_scheduler directly instead of using before_first_request
    setup_scheduler()

    return app
