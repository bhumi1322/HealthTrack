// HealthTrack - Charts JavaScript File

/**
 * Create a health metrics chart
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {string} logType - Type of health log
 * @param {Array} labels - Date/time labels for x-axis
 * @param {Array} values - Data values for y-axis
 * @param {string} unit - Unit of measurement
 */
function createHealthChart(ctx, logType, labels, values, unit) {
    // Define chart colors based on log type
    const chartColors = {
        temperature: { bg: 'rgba(255, 99, 132, 0.2)', border: 'rgb(255, 99, 132)' },
        blood_pressure: { bg: 'rgba(54, 162, 235, 0.2)', border: 'rgb(54, 162, 235)' },
        heart_rate: { bg: 'rgba(255, 159, 64, 0.2)', border: 'rgb(255, 159, 64)' },
        weight: { bg: 'rgba(75, 192, 192, 0.2)', border: 'rgb(75, 192, 192)' },
        glucose: { bg: 'rgba(153, 102, 255, 0.2)', border: 'rgb(153, 102, 255)' },
        oxygen: { bg: 'rgba(201, 203, 207, 0.2)', border: 'rgb(201, 203, 207)' },
        medication: { bg: 'rgba(255, 205, 86, 0.2)', border: 'rgb(255, 205, 86)' },
        default: { bg: 'rgba(13, 110, 253, 0.2)', border: 'rgb(13, 110, 253)' }
    };
    
    // Get color for current log type or use default
    const color = chartColors[logType] || chartColors.default;
    
    // Format the log type for display
    const formattedLogType = logType.replace(/_/g, ' ').toUpperCase();
    
    // Create chart
    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: `${formattedLogType} ${unit ? `(${unit})` : ''}`,
                data: values,
                backgroundColor: color.bg,
                borderColor: color.border,
                borderWidth: 2,
                tension: 0.1,
                fill: true,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: false
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                label += context.parsed.y;
                            }
                            return label;
                        }
                    }
                }
            }
        }
    });
}

/**
 * Create an activity summary chart
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {string} activityType - Type of activity
 * @param {Array} labels - Date labels for x-axis
 * @param {Array} values - Duration values for y-axis
 */
function createActivityChart(ctx, activityType, labels, values) {
    // Define chart colors based on activity type
    const chartColors = {
        sleep: { bg: 'rgba(153, 102, 255, 0.7)', border: 'rgb(153, 102, 255)' },
        feeding: { bg: 'rgba(255, 159, 64, 0.7)', border: 'rgb(255, 159, 64)' },
        exercise: { bg: 'rgba(75, 192, 192, 0.7)', border: 'rgb(75, 192, 192)' },
        medication: { bg: 'rgba(255, 205, 86, 0.7)', border: 'rgb(255, 205, 86)' },
        social: { bg: 'rgba(54, 162, 235, 0.7)', border: 'rgb(54, 162, 235)' },
        cognitive: { bg: 'rgba(201, 203, 207, 0.7)', border: 'rgb(201, 203, 207)' },
        default: { bg: 'rgba(13, 110, 253, 0.7)', border: 'rgb(13, 110, 253)' }
    };
    
    // Get color for current activity type or use default
    const color = chartColors[activityType] || chartColors.default;
    
    // Format the activity type for display
    const formattedActivityType = activityType.replace(/_/g, ' ').toUpperCase();
    
    // Create chart
    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: `${formattedActivityType} (minutes)`,
                data: values,
                backgroundColor: color.bg,
                borderColor: color.border,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Duration (minutes)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Date'
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        }
    });
}

/**
 * Create a multi-metric health chart for dashboard
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {Object} datasets - Object containing metrics data
 */
function createDashboardHealthChart(ctx, datasets) {
    // Chart configuration
    const config = {
        type: 'line',
        data: {
            datasets: []
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            scales: {
                y: {
                    beginAtZero: false
                }
            },
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        }
    };
    
    // Add datasets
    for (const [metric, data] of Object.entries(datasets)) {
        if (data.values.length > 0) {
            // Add labels from the first dataset with data
            if (!config.data.labels) {
                config.data.labels = data.labels;
            }
            
            // Define chart colors based on metric
            const chartColors = {
                temperature: { bg: 'rgba(255, 99, 132, 0.2)', border: 'rgb(255, 99, 132)' },
                blood_pressure: { bg: 'rgba(54, 162, 235, 0.2)', border: 'rgb(54, 162, 235)' },
                heart_rate: { bg: 'rgba(255, 159, 64, 0.2)', border: 'rgb(255, 159, 64)' },
                weight: { bg: 'rgba(75, 192, 192, 0.2)', border: 'rgb(75, 192, 192)' },
                glucose: { bg: 'rgba(153, 102, 255, 0.2)', border: 'rgb(153, 102, 255)' },
                oxygen: { bg: 'rgba(201, 203, 207, 0.2)', border: 'rgb(201, 203, 207)' },
                default: { bg: 'rgba(13, 110, 253, 0.2)', border: 'rgb(13, 110, 253)' }
            };
            
            const color = chartColors[metric] || chartColors.default;
            const formattedMetric = metric.replace(/_/g, ' ').toUpperCase();
            
            config.data.datasets.push({
                label: `${formattedMetric} ${data.unit ? `(${data.unit})` : ''}`,
                data: data.values,
                backgroundColor: color.bg,
                borderColor: color.border,
                borderWidth: 2,
                tension: 0.1,
                fill: false,
                pointRadius: 3,
                pointHoverRadius: 5,
                yAxisID: metric
            });
            
            // Add a y-axis for this dataset
            if (config.options.scales[metric]) {
                config.options.scales[metric] = {
                    type: 'linear',
                    display: true,
                    position: config.data.datasets.length % 2 === 0 ? 'left' : 'right',
                    grid: {
                        drawOnChartArea: false
                    },
                    title: {
                        display: true,
                        text: formattedMetric
                    }
                };
            }
        }
    }
    
    // Create chart
    return new Chart(ctx, config);
}

/**
 * Create a medication adherence chart
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {Array} labels - Date labels for x-axis
 * @param {Array} scheduled - Number of scheduled medications
 * @param {Array} taken - Number of taken medications
 */
function createMedicationAdherenceChart(ctx, labels, scheduled, taken) {
    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Scheduled',
                    data: scheduled,
                    backgroundColor: 'rgba(54, 162, 235, 0.7)',
                    borderColor: 'rgb(54, 162, 235)',
                    borderWidth: 1
                },
                {
                    label: 'Taken',
                    data: taken,
                    backgroundColor: 'rgba(75, 192, 192, 0.7)',
                    borderColor: 'rgb(75, 192, 192)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    },
                    title: {
                        display: true,
                        text: 'Count'
                    }
                }
            },
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        }
    });
}

/**
 * Create a pie chart for activity distribution
 * @param {CanvasRenderingContext2D} ctx - Canvas context
 * @param {Array} labels - Activity type labels
 * @param {Array} values - Duration values
 */
function createActivityDistributionChart(ctx, labels, values) {
    // Colors for different activity types
    const backgroundColors = [
        'rgba(153, 102, 255, 0.7)',
        'rgba(255, 159, 64, 0.7)',
        'rgba(75, 192, 192, 0.7)',
        'rgba(255, 205, 86, 0.7)',
        'rgba(54, 162, 235, 0.7)',
        'rgba(201, 203, 207, 0.7)',
        'rgba(255, 99, 132, 0.7)'
    ];
    
    const borderColors = [
        'rgb(153, 102, 255)',
        'rgb(255, 159, 64)',
        'rgb(75, 192, 192)',
        'rgb(255, 205, 86)',
        'rgb(54, 162, 235)',
        'rgb(201, 203, 207)',
        'rgb(255, 99, 132)'
    ];
    
    return new Chart(ctx, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: values,
                backgroundColor: backgroundColors.slice(0, labels.length),
                borderColor: borderColors.slice(0, labels.length),
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = Math.round((value / total) * 100);
                            return `${label}: ${value} mins (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}
