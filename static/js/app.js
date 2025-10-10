/**
 * Baseball Analytics System - Main JavaScript Application
 */

class BaseballAnalytics {
    constructor() {
        this.apiBaseUrl = '/api';
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.checkSystemHealth();
        this.initializeTooltips();
    }

    setupEventListeners() {
        // Global error handler for fetch requests
        window.addEventListener('unhandledrejection', (event) => {
            console.error('Unhandled promise rejection:', event.reason);
            this.showNotification('システムエラーが発生しました', 'error');
        });

        // Auto-refresh system status
        setInterval(() => {
            this.checkSystemHealth();
        }, 60000); // Check every minute

        // Session heartbeat to keep session alive
        setInterval(() => {
            this.sendHeartbeat();
        }, 300000); // Every 5 minutes

        // Check for session timeout
        setInterval(() => {
            this.checkSessionStatus();
        }, 60000); // Every minute

        // Auto-cleanup old notifications and progress
        setInterval(() => {
            this.cleanupOldData();
        }, 3600000); // Every hour
    }

    initializeTooltips() {
        // Initialize Bootstrap tooltips
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    async checkSystemHealth() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/health`);
            const data = await response.json();
            
            const statusElement = document.getElementById('system-status');
            if (statusElement) {
                if (data.status === 'healthy') {
                    statusElement.className = 'badge bg-success';
                    statusElement.innerHTML = '<i class="bi bi-check-circle"></i> システム稼働中';
                } else {
                    statusElement.className = 'badge bg-warning';
                    statusElement.innerHTML = '<i class="bi bi-exclamation-triangle"></i> システム警告';
                }
            }
        } catch (error) {
            console.error('Health check failed:', error);
            const statusElement = document.getElementById('system-status');
            if (statusElement) {
                statusElement.className = 'badge bg-danger';
                statusElement.innerHTML = '<i class="bi bi-x-circle"></i> システムエラー';
            }
        }
    }

    showNotification(message, type = 'info', duration = 5000) {
        const alertClass = type === 'error' ? 'danger' : type;
        const alertHtml = `
            <div class="alert alert-${alertClass} alert-dismissible fade show" role="alert">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;

        // Find or create notification container
        let container = document.getElementById('notification-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notification-container';
            container.className = 'position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1050';
            document.body.appendChild(container);
        }

        container.insertAdjacentHTML('beforeend', alertHtml);

        // Auto-dismiss after duration
        if (duration > 0) {
            setTimeout(() => {
                const alerts = container.querySelectorAll('.alert');
                if (alerts.length > 0) {
                    alerts[0].remove();
                }
            }, duration);
        }
    }

    showLoading(element, show = true) {
        if (show) {
            element.innerHTML = '<span class="loading-spinner"></span> 読み込み中...';
            element.disabled = true;
        } else {
            element.disabled = false;
        }
    }

    formatNumber(num, decimals = 0) {
        return new Intl.NumberFormat('ja-JP', {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        }).format(num);
    }

    formatDate(dateString) {
        const date = new Date(dateString);
        return new Intl.DateTimeFormat('ja-JP', {
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        }).format(date);
    }

    async fetchData(endpoint, options = {}) {
        try {
            const response = await fetch(`${this.apiBaseUrl}${endpoint}`, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error(`API request failed for ${endpoint}:`, error);
            this.showNotification(`APIリクエストが失敗しました: ${endpoint}`, 'error');
            throw error;
        }
    }

    createChart(containerId, data, options = {}) {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`Chart container not found: ${containerId}`);
            return;
        }

        const { layout = {}, config = {} } = options;

        // Default Plotly configuration
        const defaultConfig = {
            responsive: true,
            displayModeBar: true,
            locale: 'ja',
            displaylogo: false,
            modeBarButtonsToRemove: ['pan2d', 'lasso2d'],
            modeBarButtonsToAdd: ['select2d', 'resetScale2d'],
            ...config
        };

        // Default layout
        const defaultLayout = {
            font: { family: 'Arial, sans-serif', size: 12 },
            plot_bgcolor: 'white',
            paper_bgcolor: 'white',
            margin: { l: 60, r: 30, t: 60, b: 60 },
            ...layout
        };

        Plotly.newPlot(containerId, data, defaultLayout, defaultConfig);
        
        // Add event listeners for interactivity
        this.addChartEventListeners(containerId);
    }

    updateChart(containerId, data, layout = {}) {
        Plotly.react(containerId, data, layout);
    }

    exportChart(containerId, filename = 'chart', format = 'png') {
        if (window.Plotly && window.Plotly.downloadImage) {
            return Plotly.downloadImage(containerId, {
                format: format,
                width: 1200,
                height: 800,
                filename: filename
            });
        } else {
            console.error('Plotly not available for export');
            throw new Error('グラフのエクスポート機能が利用できません');
        }
    }

    addChartEventListeners(containerId) {
        const container = document.getElementById(containerId);
        if (!container) return;

        // Click event for data point details
        container.on('plotly_click', (data) => {
            if (data.points && data.points.length > 0) {
                const point = data.points[0];
                this.showDataPointDetails(point);
            }
        });

        // Hover event for enhanced tooltips
        container.on('plotly_hover', (data) => {
            if (data.points && data.points.length > 0) {
                const point = data.points[0];
                this.enhanceTooltip(point);
            }
        });

        // Selection event for data analysis
        container.on('plotly_selected', (data) => {
            if (data && data.points) {
                this.handleDataSelection(data.points);
            }
        });

        // Zoom/pan event for state tracking
        container.on('plotly_relayout', (eventData) => {
            this.trackChartInteraction('relayout', eventData);
        });
    }

    showDataPointDetails(point) {
        const details = {
            x: point.x,
            y: point.y,
            text: point.text,
            trace: point.data.name
        };

        // Create or update detail popup
        let popup = document.getElementById('chart-detail-popup');
        if (!popup) {
            popup = document.createElement('div');
            popup.id = 'chart-detail-popup';
            popup.className = 'position-fixed bg-white border rounded shadow p-3';
            popup.style.cssText = 'z-index: 1060; max-width: 300px; display: none;';
            document.body.appendChild(popup);
        }

        popup.innerHTML = `
            <h6>データ詳細</h6>
            <ul class="list-unstyled mb-0">
                <li><strong>X値:</strong> ${details.x}</li>
                <li><strong>Y値:</strong> ${details.y}</li>
                ${details.text ? `<li><strong>詳細:</strong> ${details.text}</li>` : ''}
                ${details.trace ? `<li><strong>系列:</strong> ${details.trace}</li>` : ''}
            </ul>
            <button class="btn btn-sm btn-outline-secondary mt-2" onclick="this.parentElement.style.display='none'">閉じる</button>
        `;

        // Position popup near cursor
        popup.style.display = 'block';
        popup.style.left = (point.xaxis.l2p(point.x) + 10) + 'px';
        popup.style.top = (point.yaxis.l2p(point.y) - 10) + 'px';
    }

    enhanceTooltip(point) {
        // Enhanced tooltip functionality can be added here
        console.log('Enhanced tooltip for point:', point);
    }

    handleDataSelection(points) {
        if (points.length > 0) {
            this.showNotification(`${points.length}個のデータポイントが選択されました`, 'info');
            
            // Trigger custom event for other components to handle
            const event = new CustomEvent('chartDataSelected', {
                detail: { points: points }
            });
            document.dispatchEvent(event);
        }
    }

    trackChartInteraction(type, data) {
        // Track user interactions for analytics
        console.log(`Chart interaction: ${type}`, data);
    }

    async sendHeartbeat() {
        try {
            await this.fetchData('/session/heartbeat', { method: 'POST' });
        } catch (error) {
            console.warn('Heartbeat failed:', error);
        }
    }

    async checkSessionStatus() {
        try {
            const response = await this.fetchData('/session/status');
            // Session is valid if we get a successful response
        } catch (error) {
            if (error.message.includes('401')) {
                this.showNotification('セッションが期限切れです。ページを再読み込みしてください。', 'warning', 0);
            }
        }
    }

    async cleanupOldData() {
        try {
            await this.fetchData('/session/progress/cleanup', { method: 'POST' });
            await this.fetchData('/session/notifications/cleanup', { method: 'POST' });
        } catch (error) {
            console.warn('Cleanup failed:', error);
        }
    }

    async trackProgress(taskId, onUpdate = null) {
        const checkProgress = async () => {
            try {
                const progress = await this.fetchData(`/session/progress/${taskId}`);
                
                if (onUpdate) {
                    onUpdate(progress);
                }

                if (progress.status === 'running') {
                    setTimeout(checkProgress, 1000); // Check every second
                }
            } catch (error) {
                console.error('Progress tracking failed:', error);
            }
        };

        checkProgress();
    }

    async cancelTask(taskId) {
        try {
            const response = await this.fetchData(`/session/progress/${taskId}/cancel`, {
                method: 'POST'
            });
            this.showNotification('タスクをキャンセルしました', 'info');
            return response;
        } catch (error) {
            console.error('Task cancellation failed:', error);
            this.showNotification('タスクのキャンセルに失敗しました', 'error');
            throw error;
        }
    }

    async getNotifications(unreadOnly = false) {
        try {
            const params = unreadOnly ? '?unread_only=true' : '';
            return await this.fetchData(`/session/notifications${params}`);
        } catch (error) {
            console.error('Failed to get notifications:', error);
            return { notifications: [], count: 0 };
        }
    }

    async addNotification(message, category = 'info', persistent = false) {
        try {
            await this.fetchData('/session/notifications', {
                method: 'POST',
                body: JSON.stringify({ message, category, persistent })
            });
        } catch (error) {
            console.error('Failed to add notification:', error);
        }
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.baseballAnalytics = new BaseballAnalytics();
});

// Utility functions for specific pages
const PageUtils = {
    // Data collection utilities
    dataCollection: {
        async triggerCollection(type, params = {}) {
            const endpoint = type === 'draft' ? '/data/collect/draft' : '/data/collect/stats';
            return await window.baseballAnalytics.fetchData(endpoint, {
                method: 'POST',
                body: JSON.stringify(params)
            });
        },

        updateProgress(percentage, message = '') {
            const progressBar = document.querySelector('.progress-bar');
            const progressText = document.querySelector('.progress-text');
            
            if (progressBar) {
                progressBar.style.width = `${percentage}%`;
                progressBar.setAttribute('aria-valuenow', percentage);
            }
            
            if (progressText && message) {
                progressText.textContent = message;
            }
        }
    },

    // Analytics utilities
    analytics: {
        async loadAnalysis(type, params = {}) {
            const endpoint = `/analytics/${type}`;
            return await window.baseballAnalytics.fetchData(endpoint, {
                method: 'GET'
            });
        },

        displayResults(containerId, results) {
            const container = document.getElementById(containerId);
            if (container && results) {
                // Implementation depends on result type
                container.innerHTML = JSON.stringify(results, null, 2);
            }
        }
    },

    // Visualization utilities
    visualization: {
        async generateChart(chartType, dataSource, timePeriod = 'all', filters = {}) {
            const endpoint = '/api/viz/chart/generate';
            return await window.baseballAnalytics.fetchData(endpoint, {
                method: 'POST',
                body: JSON.stringify({
                    chart_type: chartType,
                    data_source: dataSource,
                    time_period: timePeriod,
                    filters: filters
                })
            });
        },

        async generateInteractiveChart(chartType, dataSource, interactiveConfig = {}) {
            const endpoint = '/api/viz/chart/interactive';
            return await window.baseballAnalytics.fetchData(endpoint, {
                method: 'POST',
                body: JSON.stringify({
                    chart_type: chartType,
                    data_source: dataSource,
                    interactive_config: interactiveConfig
                })
            });
        },

        async loadPresetChart(presetId) {
            const endpoint = `/api/viz/chart/preset/${presetId}`;
            return await window.baseballAnalytics.fetchData(endpoint);
        },

        async exportChart(chartData, format = 'png', filename = 'chart') {
            const endpoint = '/api/viz/chart/export';
            return await window.baseballAnalytics.fetchData(endpoint, {
                method: 'POST',
                body: JSON.stringify({
                    chart_data: chartData,
                    format: format,
                    filename: filename
                })
            });
        },

        createInteractiveChart(containerId, data, options = {}) {
            const config = {
                displayModeBar: true,
                modeBarButtonsToAdd: ['pan2d', 'select2d', 'lasso2d', 'resetScale2d'],
                responsive: true,
                scrollZoom: true,
                doubleClick: 'reset+autosize',
                ...options.config
            };

            const layout = {
                hovermode: 'closest',
                dragmode: 'zoom',
                ...options.layout
            };

            window.baseballAnalytics.createChart(containerId, data, { layout, config });
        },

        enableRealTimeUpdates(containerId, updateInterval = 5000, dataSourceFunc = null) {
            if (!dataSourceFunc) {
                console.warn('Real-time updates require a data source function');
                return null;
            }

            const updateTimer = setInterval(async () => {
                try {
                    const newData = await dataSourceFunc();
                    if (newData) {
                        window.baseballAnalytics.updateChart(containerId, newData);
                    }
                } catch (error) {
                    console.error('Real-time update failed:', error);
                }
            }, updateInterval);

            return updateTimer;
        },

        disableRealTimeUpdates(updateTimer) {
            if (updateTimer) {
                clearInterval(updateTimer);
            }
        },

        addChartFilters(containerId, filterConfig) {
            // Add filter functionality to existing chart
            const container = document.getElementById(containerId);
            if (!container) return;

            // Create filter UI
            const filterDiv = document.createElement('div');
            filterDiv.className = 'chart-filters mb-3 p-3 border rounded';
            filterDiv.innerHTML = this.generateFilterHTML(filterConfig);

            // Insert before chart
            container.parentNode.insertBefore(filterDiv, container);

            // Add event listeners
            this.attachFilterListeners(filterDiv, containerId, filterConfig);
        },

        generateFilterHTML(filterConfig) {
            let html = '<h6>フィルター</h6><div class="row">';
            
            filterConfig.forEach((filter, index) => {
                html += `
                    <div class="col-md-3 mb-2">
                        <label class="form-label">${filter.label}</label>
                        <select class="form-select chart-filter" data-filter="${filter.key}">
                            <option value="">すべて</option>
                `;
                
                filter.options.forEach(option => {
                    html += `<option value="${option.value}">${option.label}</option>`;
                });
                
                html += '</select></div>';
            });
            
            html += '</div>';
            return html;
        },

        attachFilterListeners(filterDiv, containerId, filterConfig) {
            const selects = filterDiv.querySelectorAll('.chart-filter');
            selects.forEach(select => {
                select.addEventListener('change', () => {
                    this.applyChartFilters(containerId, filterDiv);
                });
            });
        },

        applyChartFilters(containerId, filterDiv) {
            const filters = {};
            const selects = filterDiv.querySelectorAll('.chart-filter');
            
            selects.forEach(select => {
                if (select.value) {
                    filters[select.dataset.filter] = select.value;
                }
            });

            // Trigger filter event
            const event = new CustomEvent('chartFiltersChanged', {
                detail: { containerId, filters }
            });
            document.dispatchEvent(event);
        }
    }
};