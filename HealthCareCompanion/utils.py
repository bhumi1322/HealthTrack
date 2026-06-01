import json
from datetime import datetime, timedelta
from flask import render_template_string
from flask_mail import Message
from sqlalchemy import func, and_

from app import mail, db
from models import HealthLog, ActivityLog, Reminder, Notification, User

def send_reminder_email(user, reminder):
    """
    Send a reminder email to the user
    """
    if not user.email:
        return False
    
    subject = f"Reminder: {reminder.title}"
    
    # Basic HTML template for the email
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
            .container { max-width: 600px; margin: 0 auto; padding: 20px; }
            .header { background-color: #4a6da7; color: white; padding: 10px 20px; }
            .content { padding: 20px; border: 1px solid #ddd; }
            .footer { text-align: center; margin-top: 20px; font-size: 0.8em; color: #777; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>HealthTrack Reminder</h2>
            </div>
            <div class="content">
                <p>Hello {{ user.first_name }},</p>
                <h3>{{ reminder.title }}</h3>
                <p><strong>Scheduled for:</strong> {{ reminder.scheduled_time.strftime('%Y-%m-%d %H:%M') }}</p>
                {% if reminder.description %}
                <p><strong>Description:</strong> {{ reminder.description }}</p>
                {% endif %}
                <p><strong>Type:</strong> {{ reminder.reminder_type|capitalize }}</p>
                <p>This is an automated reminder from the HealthTrack system.</p>
            </div>
            <div class="footer">
                <p>HealthTrack - Health Monitoring for Infants and Seniors</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    html_content = render_template_string(
        html_template,
        user=user,
        reminder=reminder
    )
    
    msg = Message(
        subject=subject,
        recipients=[user.email],
        html=html_content
    )
    
    mail.send(msg)
    return True

def check_due_reminders(user_id):
    """
    Check for reminders that are due within the next 15 minutes
    """
    now = datetime.now()
    due_time = now + timedelta(minutes=15)
    
    # Get reminders that are due and active
    due_reminders = Reminder.query.filter(
        Reminder.user_id == user_id,
        Reminder.is_active == True,
        Reminder.scheduled_time <= due_time,
        Reminder.scheduled_time >= now
    ).all()
    
    return due_reminders

def generate_report(user_id, report_type, start_date, end_date):
    """
    Generate a report based on the specified type and date range
    """
    user = User.query.get(user_id)
    if not user:
        return "User not found"
    
    # Adjust end_date to include the entire day
    end_date_adjusted = datetime.combine(end_date, datetime.max.time())
    start_date_adjusted = datetime.combine(start_date, datetime.min.time())
    
    report_content = {
        "user": {
            "name": user.get_full_name(),
            "type": user.user_type,
            "age": (datetime.now().date() - user.date_of_birth).days // 365
        },
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat()
        },
        "data": {}
    }
    
    if report_type in ['health', 'comprehensive']:
        # Get health logs for the date range
        health_logs = HealthLog.query.filter(
            HealthLog.user_id == user_id,
            HealthLog.created_at >= start_date_adjusted,
            HealthLog.created_at <= end_date_adjusted
        ).order_by(HealthLog.created_at).all()
        
        # Group health logs by type
        health_data = {}
        for log in health_logs:
            if log.log_type not in health_data:
                health_data[log.log_type] = []
            
            health_data[log.log_type].append({
                "date": log.created_at.isoformat(),
                "value": log.log_value,
                "unit": log.log_unit,
                "notes": log.notes
            })
        
        report_content["data"]["health"] = health_data
        
        # Calculate health statistics if there are numeric values
        health_stats = {}
        for log_type, logs in health_data.items():
            numeric_values = []
            for log in logs:
                try:
                    numeric_values.append(float(log["value"]))
                except (ValueError, TypeError):
                    continue
            
            if numeric_values:
                health_stats[log_type] = {
                    "average": sum(numeric_values) / len(numeric_values),
                    "min": min(numeric_values),
                    "max": max(numeric_values),
                    "count": len(numeric_values)
                }
        
        report_content["data"]["health_stats"] = health_stats
    
    if report_type in ['activity', 'comprehensive']:
        # Get activity logs for the date range
        activity_logs = ActivityLog.query.filter(
            ActivityLog.user_id == user_id,
            ActivityLog.created_at >= start_date_adjusted,
            ActivityLog.created_at <= end_date_adjusted
        ).order_by(ActivityLog.created_at).all()
        
        # Group activity logs by type
        activity_data = {}
        for log in activity_logs:
            if log.activity_type not in activity_data:
                activity_data[log.activity_type] = []
            
            log_entry = {
                "date": log.created_at.isoformat(),
                "notes": log.notes
            }
            
            if log.duration:
                log_entry["duration"] = log.duration
            
            if log.intensity:
                log_entry["intensity"] = log.intensity
            
            if log.start_time and log.end_time:
                log_entry["start_time"] = log.start_time.isoformat()
                log_entry["end_time"] = log.end_time.isoformat()
            
            activity_data[log.activity_type].append(log_entry)
        
        report_content["data"]["activity"] = activity_data
        
        # Calculate activity statistics
        activity_stats = {}
        for activity_type, logs in activity_data.items():
            durations = [log.get("duration", 0) for log in logs if log.get("duration")]
            
            if durations:
                activity_stats[activity_type] = {
                    "total_duration": sum(durations),
                    "average_duration": sum(durations) / len(durations),
                    "count": len(durations)
                }
        
        report_content["data"]["activity_stats"] = activity_stats
    
    if report_type in ['medication', 'comprehensive']:
        # Get medication logs (health logs with medication type or activity logs with medication type)
        medication_health_logs = HealthLog.query.filter(
            HealthLog.user_id == user_id,
            HealthLog.log_type == 'medication',
            HealthLog.created_at >= start_date_adjusted,
            HealthLog.created_at <= end_date_adjusted
        ).order_by(HealthLog.created_at).all()
        
        medication_activity_logs = ActivityLog.query.filter(
            ActivityLog.user_id == user_id,
            ActivityLog.activity_type == 'medication',
            ActivityLog.created_at >= start_date_adjusted,
            ActivityLog.created_at <= end_date_adjusted
        ).order_by(ActivityLog.created_at).all()
        
        medication_data = []
        
        for log in medication_health_logs:
            medication_data.append({
                "date": log.created_at.isoformat(),
                "value": log.log_value,
                "unit": log.log_unit,
                "notes": log.notes,
                "source": "health_log"
            })
        
        for log in medication_activity_logs:
            log_entry = {
                "date": log.created_at.isoformat(),
                "notes": log.notes,
                "source": "activity_log"
            }
            
            if log.duration:
                log_entry["duration"] = log.duration
            
            medication_data.append(log_entry)
        
        # Sort by date
        medication_data.sort(key=lambda x: x["date"])
        
        report_content["data"]["medication"] = medication_data
    
    # Convert to pretty-printed JSON
    return json.dumps(report_content, indent=2)

def generate_recommendations(user_id, recommendation_type, health_goal, data_timeframe, special_considerations=None):
    """
    Generate personalized recommendations based on health and activity data
    
    Parameters:
    - user_id: The user ID
    - recommendation_type: Type of recommendations to generate (diet, activity, wellness, comprehensive)
    - health_goal: The user's health goal (maintain, improve, weight_management, etc.)
    - data_timeframe: Time period to analyze (week, month, three_months, all)
    - special_considerations: Any special considerations or restrictions
    
    Returns:
    - A dictionary with title and content for the recommendation
    """
    user = User.query.get(user_id)
    if not user:
        return None
    
    # Determine date range based on timeframe
    end_date = datetime.now()
    if data_timeframe == 'week':
        start_date = end_date - timedelta(days=7)
    elif data_timeframe == 'month':
        start_date = end_date - timedelta(days=30)
    elif data_timeframe == 'three_months':
        start_date = end_date - timedelta(days=90)
    else:  # all available data
        start_date = datetime(2000, 1, 1)  # Use a very old date to include all records
    
    # Get health logs for the specified date range
    health_logs = HealthLog.query.filter(
        HealthLog.user_id == user_id,
        HealthLog.created_at >= start_date,
        HealthLog.created_at <= end_date
    ).order_by(HealthLog.created_at).all()
    
    # Get activity logs for the specified date range
    activity_logs = ActivityLog.query.filter(
        ActivityLog.user_id == user_id,
        ActivityLog.created_at >= start_date,
        ActivityLog.created_at <= end_date
    ).order_by(ActivityLog.created_at).all()
    
    # Generate title based on recommendation type and health goal
    title_prefix = "Your Personalized"
    if recommendation_type == 'diet':
        title = f"{title_prefix} Diet Plan"
    elif recommendation_type == 'activity':
        title = f"{title_prefix} Activity Plan"
    elif recommendation_type == 'wellness':
        title = f"{title_prefix} Wellness Plan"
    else:  # comprehensive
        title = f"{title_prefix} Health & Wellness Plan"
    
    # Add goal to title
    goal_text = health_goal.replace('_', ' ').title()
    title += f" for {goal_text}"
    
    # Build recommendation content based on user type, health data, and goals
    content = "<div class='recommendation-sections'>"
    
    # Introduction section
    content += f"""
    <div class='recommendation-section'>
        <h4>Introduction</h4>
        <p>This personalized plan has been generated based on your health data from the past 
        {data_timeframe.replace('_', ' ')}. It's designed to help you achieve your goal of 
        <strong>{goal_text}</strong>.</p>
    """
    
    if special_considerations:
        content += f"<p>Special considerations have been made for: {special_considerations}</p>"
    
    content += "</div>"
    
    # Analysis of current health status
    content += """
    <div class='recommendation-section'>
        <h4>Your Current Health Status</h4>
    """
    
    # Process health data by type
    health_data = {}
    for log in health_logs:
        if log.log_type not in health_data:
            health_data[log.log_type] = []
        
        try:
            value = float(log.log_value)
            health_data[log.log_type].append({
                'value': value,
                'unit': log.log_unit,
                'date': log.created_at
            })
        except (ValueError, TypeError):
            # Skip non-numeric values for statistical analysis
            pass
    
    # Add health insights
    if health_data:
        content += "<ul>"
        for log_type, logs in health_data.items():
            if logs:
                # Calculate average
                values = [log['value'] for log in logs]
                avg = sum(values) / len(values)
                recent = logs[-1]['value'] if logs else None
                unit = logs[0]['unit'] if logs and logs[0]['unit'] else ''
                
                content += f"<li><strong>{log_type.title()}:</strong> "
                if recent is not None:
                    content += f"Latest: {recent}{unit}, Average: {avg:.1f}{unit} "
                
                # Add trend if there are enough data points
                if len(logs) >= 3:
                    first_half = values[:len(values)//2]
                    second_half = values[len(values)//2:]
                    avg_first = sum(first_half) / len(first_half)
                    avg_second = sum(second_half) / len(second_half)
                    
                    if avg_second > avg_first * 1.05:
                        content += "(Increasing trend) "
                    elif avg_second < avg_first * 0.95:
                        content += "(Decreasing trend) "
                    else:
                        content += "(Stable) "
                
                content += "</li>"
        content += "</ul>"
    else:
        content += "<p>Not enough health data available for analysis. Continue logging your health metrics regularly.</p>"
    
    content += "</div>"
    
    # Process activity data by type
    activity_data = {}
    for log in activity_logs:
        if log.activity_type not in activity_data:
            activity_data[log.activity_type] = []
        
        activity_data[log.activity_type].append({
            'duration': log.duration,
            'intensity': log.intensity,
            'date': log.created_at
        })
    
    # Add activity insights
    if activity_data:
        content += """
        <div class='recommendation-section'>
            <h4>Your Activity Patterns</h4>
            <ul>
        """
        for activity_type, logs in activity_data.items():
            if logs and any(log.get('duration') for log in logs):
                durations = [log.get('duration', 0) for log in logs if log.get('duration')]
                total_duration = sum(durations)
                avg_duration = total_duration / len(durations) if durations else 0
                days_with_activity = len(set(log['date'].date() for log in logs))
                
                content += f"<li><strong>{activity_type.title()}:</strong> "
                if durations:
                    content += f"{len(logs)} sessions, Total: {total_duration} minutes, Average: {avg_duration:.1f} minutes per session, "
                    content += f"Activity on {days_with_activity} different days"
                content += "</li>"
        
        content += """
            </ul>
        </div>
        """
    
    # Tailor recommendations based on user type and recommendation type
    content += f"""
    <div class='recommendation-section'>
        <h4>Your Personalized {recommendation_type.title()} Recommendations</h4>
    """
    
    # Generate recommendations based on user type
    if user.user_type == 'infant':
        if recommendation_type in ['diet', 'comprehensive']:
            content += """
            <h5>Diet Recommendations</h5>
            <ul>
                <li>Regular feeding schedule to ensure consistent nutrition intake</li>
                <li>Introduce a variety of foods to develop taste preferences and provide diverse nutrients</li>
                <li>Focus on nutrient-dense foods rich in iron, calcium, and essential vitamins</li>
                <li>Ensure adequate hydration throughout the day</li>
                <li>Monitor for any food allergies or intolerances</li>
            </ul>
            """
        
        if recommendation_type in ['activity', 'comprehensive']:
            content += """
            <h5>Activity Recommendations</h5>
            <ul>
                <li>Regular tummy time to strengthen neck and shoulder muscles</li>
                <li>Interactive play sessions with colorful toys to stimulate cognitive development</li>
                <li>Gentle movements and stretches to promote motor skill development</li>
                <li>Exposure to different environments for sensory stimulation</li>
                <li>Establish consistent sleep routines for proper rest and development</li>
            </ul>
            """
    elif user.user_type == 'senior':
        if recommendation_type in ['diet', 'comprehensive']:
            content += """
            <h5>Diet Recommendations</h5>
            <ul>
                <li>Focus on nutrient-dense foods to maximize nutritional intake</li>
                <li>Adequate protein intake to maintain muscle mass and strength</li>
                <li>Include calcium and vitamin D rich foods for bone health</li>
                <li>Incorporate fiber-rich foods for digestive health</li>
                <li>Maintain proper hydration with regular fluid intake</li>
                <li>Consider smaller, more frequent meals if appetite is decreased</li>
            </ul>
            """
        
        if recommendation_type in ['activity', 'comprehensive']:
            content += """
            <h5>Activity Recommendations</h5>
            <ul>
                <li>Regular low-impact exercises such as walking, swimming, or chair exercises</li>
                <li>Balance training to prevent falls and maintain stability</li>
                <li>Strength training with light weights to preserve muscle mass</li>
                <li>Gentle stretching routines to maintain flexibility</li>
                <li>Social activities to promote mental wellbeing and cognitive function</li>
                <li>Rest periods between activities to prevent excessive fatigue</li>
            </ul>
            """
    
    # Add wellness recommendations for all user types
    if recommendation_type in ['wellness', 'comprehensive']:
        content += """
        <h5>Wellness Recommendations</h5>
        <ul>
        """
        
        if user.user_type == 'infant':
            content += """
            <li>Establish consistent sleep routines for proper development</li>
            <li>Regular check-ups to monitor growth and development</li>
            <li>Age-appropriate stimulation through play and interaction</li>
            <li>Maintain a calm and secure environment</li>
            <li>Regular skin care and hygiene practices</li>
            """
        elif user.user_type == 'senior':
            content += """
            <li>Prioritize quality sleep with consistent sleep and wake times</li>
            <li>Engage in regular cognitive activities to maintain mental sharpness</li>
            <li>Maintain social connections to prevent isolation</li>
            <li>Practice stress management techniques like deep breathing or meditation</li>
            <li>Regular health screenings and medication management</li>
            <li>Create a safe home environment to prevent accidents</li>
            """
        
        content += "</ul>"
    
    # Add goal-specific recommendations
    if health_goal == 'weight_management':
        content += """
        <h5>Weight Management Strategies</h5>
        <ul>
            <li>Monitor portion sizes to maintain appropriate caloric intake</li>
            <li>Focus on nutrient-dense foods that provide satiety</li>
            <li>Regular physical activity appropriate for your age and condition</li>
            <li>Stay hydrated, as thirst can sometimes be mistaken for hunger</li>
            <li>Consistent meal times to regulate metabolism</li>
        </ul>
        """
    elif health_goal == 'sleep':
        content += """
        <h5>Sleep Improvement Strategies</h5>
        <ul>
            <li>Establish a consistent sleep schedule</li>
            <li>Create a calming bedtime routine</li>
            <li>Ensure the sleeping environment is comfortable and free from distractions</li>
            <li>Limit screen time before bed</li>
            <li>Consider light physical activity during the day, but not close to bedtime</li>
        </ul>
        """
    
    content += "</div>"
    
    # Implementation plan
    content += """
    <div class='recommendation-section'>
        <h4>Implementation Plan</h4>
        <ol>
            <li>Start with small, manageable changes rather than trying to implement everything at once</li>
            <li>Track your progress using the Health and Activity Logs in the app</li>
            <li>Set reminders for key activities using the Reminders feature</li>
            <li>Review your progress weekly and adjust as needed</li>
            <li>Generate a new recommendation plan in 4-6 weeks to adapt to your changing health status</li>
        </ol>
    </div>
    """
    
    # Additional resources
    content += """
    <div class='recommendation-section'>
        <h4>Additional Resources</h4>
        <p>Remember that these recommendations are generated based on your recorded health data and general best practices. For personalized medical advice, please consult with your healthcare provider.</p>
    </div>
    """
    
    content += "</div>"  # Close recommendation-sections div
    
    return {
        "title": title,
        "content": content
    }
