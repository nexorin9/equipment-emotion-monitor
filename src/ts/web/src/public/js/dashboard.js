// Equipment Emotion Monitor - Dashboard JavaScript

// Global state
let devices = [];
let alerts = [];
let socket = null;
let emotionGaugeChart = null;
let emotionHistoryChart = null;
let ewmaChart = null;

// Initialize the dashboard
document.addEventListener('DOMContentLoaded', () => {
  initSocket();
  loadDevices();
  loadAlerts();
  updateTime();
  setInterval(updateTime, 1000);
});

// Initialize Socket.IO connection
function initSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const socketUrl = `${protocol}//${window.location.host}`;

  try {
    socket = io(socketUrl, {
      transports: ['websocket', 'polling']
    });

    socket.on('connect', () => {
      console.log('Connected to WebSocket server');
      socket.emit('subscribe:devices');
      socket.emit('subscribe:alerts');
    });

    socket.on('device:update', (data) => {
      updateDevice(data);
    });

    socket.on('alert:new', (data) => {
      addAlert(data);
    });

    socket.on('disconnect', () => {
      console.log('Disconnected from WebSocket server');
    });
  } catch (e) {
    console.log('WebSocket connection not available, using polling');
  }
}

// Load devices from API
async function loadDevices() {
  try {
    const response = await fetch('/api/devices');
    const data = await response.json();
    devices = data.devices;
    renderDeviceCards();
    updateStats();
  } catch (error) {
    console.error('Failed to load devices:', error);
  }
}

// Load alerts from API
async function loadAlerts() {
  try {
    const response = await fetch('/api/alerts');
    const data = await response.json();
    alerts = data.alerts;
    renderAlertsTable();
  } catch (error) {
    console.error('Failed to load alerts:', error);
  }
}

// Render device cards
function renderDeviceCards() {
  const container = document.getElementById('deviceCards');
  if (!container) return;

  container.innerHTML = devices.map(device => `
    <div class="col-md-4 col-lg-3">
      <div class="device-card ${device.status}" onclick="showDeviceDetail('${device.id}')">
        <div class="device-name">${device.name}</div>
        <div class="device-type">${getDeviceTypeName(device.type)}</div>
        <div class="emotion-index-container">
          <span class="emotion-label">心情指数</span>
          <div class="emotion-bar">
            <div class="emotion-bar-fill ${getEmotionClass(device.emotionIndex)}"
                 style="width: ${device.emotionIndex}%"></div>
          </div>
          <span class="emotion-value ${getEmotionClass(device.emotionIndex)}">${device.emotionIndex}</span>
        </div>
        <div>
          <span class="status-badge ${device.status}">${getStatusName(device.status)}</span>
        </div>
      </div>
    </div>
  `).join('');
}

// Update device in list
function updateDevice(data) {
  const index = devices.findIndex(d => d.id === data.id);
  if (index >= 0) {
    devices[index] = { ...devices[index], ...data };
    renderDeviceCards();
    updateStats();
  }
}

// Update statistics
function updateStats() {
  const total = devices.length;
  const attention = devices.filter(d => d.status === 'attention').length;
  const warning = devices.filter(d => d.status === 'warning').length;
  const urgent = devices.filter(d => d.status === 'urgent').length;

  document.getElementById('totalDevices').textContent = total;
  document.getElementById('attentionCount').textContent = attention;
  document.getElementById('warningCount').textContent = warning;
  document.getElementById('urgentCount').textContent = urgent;
}

// Render alerts table
function renderAlertsTable() {
  const tbody = document.getElementById('alertsTable');
  if (!tbody) return;

  if (alerts.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">暂无预警信息</td></tr>';
    return;
  }

  tbody.innerHTML = alerts.map(alert => `
    <tr>
      <td>${formatTime(alert.timestamp)}</td>
      <td>${alert.deviceName}</td>
      <td><span class="alert-level ${alert.level}">${getAlertLevelName(alert.level)}</span></td>
      <td>${alert.message}</td>
      <td>
        ${!alert.acknowledged ?
          `<button class="ack-btn btn btn-sm btn-primary" onclick="acknowledgeAlert('${alert.id}')">确认</button>` :
          '<span class="text-success">已确认</span>'
        }
      </td>
    </tr>
  `).join('');
}

// Add new alert
function addAlert(data) {
  alerts.unshift(data);
  if (alerts.length > 50) alerts.pop();
  renderAlertsTable();
}

// Acknowledge alert
async function acknowledgeAlert(alertId) {
  try {
    await fetch(`/api/alerts/${alertId}/acknowledge`, { method: 'POST' });
    const alert = alerts.find(a => a.id === alertId);
    if (alert) {
      alert.acknowledged = true;
      renderAlertsTable();
    }
  } catch (error) {
    console.error('Failed to acknowledge alert:', error);
  }
}

// Show device detail modal
async function showDeviceDetail(deviceId) {
  try {
    const response = await fetch(`/api/devices/${deviceId}`);
    const device = await response.json();

    document.getElementById('detailDeviceName').textContent = device.name;

    const modal = new bootstrap.Modal(document.getElementById('deviceDetailModal'));
    modal.show();

    // Load emotion history
    const historyResponse = await fetch(`/api/devices/${deviceId}/emotion-history`);
    const historyData = await historyResponse.json();

    renderEmotionGauge(device.emotionIndex);
    renderEmotionHistory(historyData.history);
  } catch (error) {
    console.error('Failed to load device detail:', error);
  }
}

// Render emotion gauge chart
function renderEmotionGauge(emotionIndex) {
  const ctx = document.getElementById('emotionGaugeChart');
  if (!ctx) return;

  if (emotionGaugeChart) {
    emotionGaugeChart.destroy();
  }

  emotionGaugeChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      datasets: [{
        data: [emotionIndex, 100 - emotionIndex],
        backgroundColor: [getEmotionColor(emotionIndex), '#e9ecef']
      }]
    },
    options: {
      responsive: true,
      cutout: '70%',
      plugins: {
        legend: { display: false },
        title: {
          display: true,
          text: `心情指数: ${emotionIndex}`,
          font: { size: 18 }
        }
      }
    }
  });
}

// Render emotion history chart
function renderEmotionHistory(history) {
  const ctx = document.getElementById('emotionHistoryChart');
  if (!ctx) return;

  if (emotionHistoryChart) {
    emotionHistoryChart.destroy();
  }

  emotionHistoryChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: history.map(h => new Date(h.timestamp).toLocaleTimeString()),
      datasets: [{
        label: '心情指数',
        data: history.map(h => h.emotionIndex),
        borderColor: '#28a745',
        backgroundColor: 'rgba(40, 167, 69, 0.1)',
        fill: true,
        tension: 0.4
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false }
      },
      scales: {
        y: { min: 0, max: 100 }
      }
    }
  });
}

// Update time display
function updateTime() {
  const now = new Date();
  document.getElementById('currentTime').textContent = now.toLocaleString('zh-CN');
}

// Helper functions
function getDeviceTypeName(type) {
  const types = {
    'infusion_pump': '输液泵',
    'monitor': '监护仪',
    'anesthesia_machine': '麻醉机'
  };
  return types[type] || type;
}

function getStatusName(status) {
  const statuses = {
    'normal': '正常',
    'attention': '关注',
    'warning': '警告',
    'urgent': '紧急'
  };
  return statuses[status] || status;
}

function getAlertLevelName(level) {
  const levels = {
    'normal': '正常',
    'attention': '关注',
    'warning': '警告',
    'urgent': '紧急'
  };
  return levels[level] || level;
}

function getEmotionClass(index) {
  if (index >= 70) return 'high';
  if (index >= 40) return 'medium';
  return 'low';
}

function getEmotionColor(index) {
  if (index >= 70) return '#28a745';
  if (index >= 40) return '#ffc107';
  return '#dc3545';
}

function formatTime(timestamp) {
  return new Date(timestamp).toLocaleString('zh-CN');
}