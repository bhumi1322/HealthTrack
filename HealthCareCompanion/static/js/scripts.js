// HealthTrack - Main JavaScript File

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    const tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    const popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Notification handling
    const notificationBtns = document.querySelectorAll('.notification-read-btn');
    notificationBtns.forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const notificationId = this.getAttribute('data-notification-id');
            
            fetch(`/mark_notification_read/${notificationId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Remove or visually mark the notification as read
                    const notificationElement = this.closest('.notification-item');
                    notificationElement.classList.add('text-muted');
                    notificationElement.querySelector('.badge').classList.replace('bg-danger', 'bg-secondary');
                    this.disabled = true;
                    this.innerHTML = 'Read';
                }
            })
            .catch(error => {
                console.error('Error marking notification as read:', error);
            });
        });
    });
    
    // Dynamic form fields for health log
    const logTypeSelect = document.getElementById('log_type');
    const logUnitInput = document.getElementById('log_unit');
    
    if (logTypeSelect && logUnitInput) {
        logTypeSelect.addEventListener('change', function() {
            // Only set if the unit field is empty to avoid overriding user input
            if (!logUnitInput.value) {
                switch (this.value) {
                    case 'temperature':
                        logUnitInput.value = '°C';
                        break;
                    case 'blood_pressure':
                        logUnitInput.value = 'mmHg';
                        break;
                    case 'heart_rate':
                        logUnitInput.value = 'bpm';
                        break;
                    case 'weight':
                        logUnitInput.value = 'kg';
                        break;
                    case 'glucose':
                        logUnitInput.value = 'mg/dL';
                        break;
                    case 'oxygen':
                        logUnitInput.value = '%';
                        break;
                    default:
                        logUnitInput.value = '';
                }
            }
        });
    }
    
    // Auto-calculate duration from start and end times for activity log
    const startTimeField = document.getElementById('start_time');
    const endTimeField = document.getElementById('end_time');
    const durationField = document.getElementById('duration');
    
    if (startTimeField && endTimeField && durationField) {
        function calculateDuration() {
            if (startTimeField.value && endTimeField.value) {
                // Create Date objects for comparison (using arbitrary date)
                let start = new Date(`2000-01-01T${startTimeField.value}`);
                let end = new Date(`2000-01-01T${endTimeField.value}`);
                
                // Handle case where end time is on the next day
                if (end < start) {
                    end = new Date(`2000-01-02T${endTimeField.value}`);
                }
                
                // Calculate duration in minutes
                const diffMs = end - start;
                const diffMins = Math.round(diffMs / 60000);
                
                if (diffMins > 0) {
                    durationField.value = diffMins;
                }
            }
        }
        
        startTimeField.addEventListener('change', calculateDuration);
        endTimeField.addEventListener('change', calculateDuration);
    }
    
    // Toggle intensity field visibility based on activity type
    const activityTypeSelect = document.getElementById('activity_type');
    if (activityTypeSelect) {
        activityTypeSelect.addEventListener('change', function() {
            const intensityGroup = document.querySelector('.form-group.intensity-group') || 
                                  document.getElementById('intensity').closest('.col-md-6');
            
            if (this.value === 'exercise' || this.value === 'cognitive') {
                intensityGroup.style.display = 'block';
            } else {
                intensityGroup.style.display = 'none';
                document.getElementById('intensity').value = '';
            }
        });
        
        // Trigger on page load
        if (activityTypeSelect.value) {
            activityTypeSelect.dispatchEvent(new Event('change'));
        }
    }
    
    // Form validation for date ranges
    const dateRangeForms = document.querySelectorAll('form.date-range-form');
    dateRangeForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const startDate = new Date(this.querySelector('[name="start_date"]').value);
            const endDate = new Date(this.querySelector('[name="end_date"]').value);
            
            if (endDate < startDate) {
                e.preventDefault();
                Swal.fire({
                    icon: 'error',
                    title: 'Invalid Date Range',
                    text: 'End date cannot be before start date.'
                });
                return false;
            }
            
            return true;
        });
    });
    
    // Confirm deletions
    const confirmDeleteForms = document.querySelectorAll('form.confirm-delete');
    confirmDeleteForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            const form = this;
            const itemName = this.getAttribute('data-item-name') || 'item';
            
            Swal.fire({
                title: 'Are you sure?',
                text: `Do you really want to delete this ${itemName}? This cannot be undone.`,
                icon: 'warning',
                showCancelButton: true,
                confirmButtonColor: '#dc3545',
                cancelButtonColor: '#6c757d',
                confirmButtonText: 'Yes, delete it!'
            }).then((result) => {
                if (result.isConfirmed) {
                    form.submit();
                }
            });
        });
    });
    
    // Check for due reminders every 5 minutes
    function checkReminders() {
        if (document.querySelector('body.logged-in')) {
            fetch('/check_reminders')
                .then(response => response.json())
                .then(data => {
                    if (data.length > 0) {
                        data.forEach(reminder => {
                            Swal.fire({
                                title: `Reminder: ${reminder.title}`,
                                html: reminder.description || `It's time for your ${reminder.reminder_type}`,
                                icon: 'info',
                                confirmButtonText: 'OK',
                                timer: 30000
                            });
                        });
                    }
                })
                .catch(error => {
                    console.error('Error checking reminders:', error);
                });
        }
    }
    
    // Check reminders on page load
    checkReminders();
    
    // Set up interval for reminder checks (every 5 minutes)
    setInterval(checkReminders, 300000);
    
    // Add dependent validation
    const addDependentForm = document.querySelector('form#add-dependent-form');
    if (addDependentForm) {
        addDependentForm.addEventListener('submit', function(e) {
            const emailInput = this.querySelector('input[name="email"]');
            const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            
            if (!emailPattern.test(emailInput.value)) {
                e.preventDefault();
                const feedbackElement = emailInput.nextElementSibling;
                emailInput.classList.add('is-invalid');
                feedbackElement.textContent = 'Please enter a valid email address';
                return false;
            }
            
            return true;
        });
    }
    
    // Print report functionality
    const printReportBtn = document.getElementById('printReport');
    if (printReportBtn) {
        printReportBtn.addEventListener('click', function() {
            window.print();
        });
    }
});

// Function to format dates consistently
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

// Function to format times consistently
function formatTime(timeString) {
    const date = new Date(timeString);
    return date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
}
