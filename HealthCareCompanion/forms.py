from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, DateField, TimeField, BooleanField, FloatField, IntegerField, RadioField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional
from datetime import date
from models import User

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=64)])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    user_type = SelectField('I am a', choices=[('caregiver', 'Caregiver'), ('infant', 'Infant'), ('senior', 'Senior')])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already exists. Please use a different one.')
    
    def validate_date_of_birth(self, date_of_birth):
        if date_of_birth.data > date.today():
            raise ValidationError('Date of birth cannot be in the future.')

class AddDependentForm(FlaskForm):
    email = StringField('Dependent\'s Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Add Dependent')

class ProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    submit = SubmitField('Update Profile')

class HealthLogForm(FlaskForm):
    log_type = SelectField('Type', choices=[
        ('temperature', 'Temperature'),
        ('blood_pressure', 'Blood Pressure'),
        ('heart_rate', 'Heart Rate'),
        ('weight', 'Weight'),
        ('medication', 'Medication'),
        ('glucose', 'Glucose Level'),
        ('oxygen', 'Oxygen Level'),
        ('other', 'Other')
    ], validators=[DataRequired()])
    log_value = StringField('Value', validators=[DataRequired()])
    log_unit = StringField('Unit')
    notes = TextAreaField('Notes')
    submit = SubmitField('Save Health Log')

class ActivityLogForm(FlaskForm):
    activity_type = SelectField('Activity Type', choices=[
        ('sleep', 'Sleep'),
        ('feeding', 'Feeding/Meal'),
        ('exercise', 'Exercise'),
        ('medication', 'Medication'),
        ('social', 'Social Activity'),
        ('cognitive', 'Cognitive Activity'),
        ('other', 'Other')
    ], validators=[DataRequired()])
    start_time = TimeField('Start Time', format='%H:%M', validators=[Optional()])
    end_time = TimeField('End Time', format='%H:%M', validators=[Optional()])
    duration = IntegerField('Duration (minutes)', validators=[Optional()])
    intensity = SelectField('Intensity', choices=[
        ('', 'Not Applicable'),
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High')
    ])
    notes = TextAreaField('Notes')
    submit = SubmitField('Save Activity')

class ReminderForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    description = TextAreaField('Description')
    reminder_type = SelectField('Type', choices=[
        ('medication', 'Medication'),
        ('appointment', 'Appointment'),
        ('feeding', 'Feeding'),
        ('exercise', 'Exercise'),
        ('other', 'Other')
    ], validators=[DataRequired()])
    scheduled_date = DateField('Date', validators=[DataRequired()])
    scheduled_time = TimeField('Time', format='%H:%M', validators=[DataRequired()])
    recurrence = SelectField('Repeats', choices=[
        ('once', 'Once'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly')
    ], validators=[DataRequired()])
    submit = SubmitField('Save Reminder')

class ReportFilterForm(FlaskForm):
    report_type = SelectField('Report Type', choices=[
        ('health', 'Health Summary'),
        ('activity', 'Activity Summary'),
        ('medication', 'Medication Report'),
        ('comprehensive', 'Comprehensive Report')
    ], validators=[DataRequired()])
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    submit = SubmitField('Generate Report')
    
class RecommendationForm(FlaskForm):
    recommendation_type = SelectField('Recommendation Type', choices=[
        ('diet', 'Diet Recommendations'),
        ('activity', 'Activity Recommendations'),
        ('wellness', 'Wellness Plan'),
        ('comprehensive', 'Comprehensive Plan')
    ], validators=[DataRequired()])
    health_goal = SelectField('Health Goal', choices=[
        ('maintain', 'Maintain Current Health'),
        ('improve', 'Improve Overall Health'),
        ('weight_management', 'Weight Management'),
        ('strength', 'Build Strength/Mobility'),
        ('cognitive', 'Cognitive Development'),
        ('sleep', 'Better Sleep'),
        ('nutrition', 'Balanced Nutrition')
    ], validators=[DataRequired()])
    data_timeframe = SelectField('Data Timeframe', choices=[
        ('week', 'Past Week'),
        ('month', 'Past Month'),
        ('three_months', 'Past 3 Months'),
        ('all', 'All Available Data')
    ], validators=[DataRequired()])
    special_considerations = TextAreaField('Special Considerations or Restrictions')
    submit = SubmitField('Generate Recommendations')
