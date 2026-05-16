import express from 'express';
import { createServer } from 'http';
import { Server } from 'socket.io';
import path from 'path';
import { deviceRoutes } from './routes/devices';
import { alertRoutes } from './routes/alerts';
import { configRoutes } from './routes/config';
import { healthRoutes } from './routes/health';
import { setupSocketHandlers } from './sockets/handler';

const app = express();
const httpServer = createServer(app);
const io = new Server(httpServer, {
  cors: {
    origin: '*',
    methods: ['GET', 'POST']
  }
});

// Middleware
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use('/css', express.static(path.join(__dirname, 'public/css')));
app.use('/js', express.static(path.join(__dirname, 'public/js')));
app.use(express.static(path.join(__dirname, 'public')));

// View engine
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

// Root route - redirect to dashboard
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'public/dashboard.html'));
});

// Routes
app.use('/api/devices', deviceRoutes);
app.use('/api/alerts', alertRoutes);
app.use('/api/config', configRoutes);
app.use('/health', healthRoutes);

// Socket.IO handlers
setupSocketHandlers(io);

// Export for testing
export { app, httpServer, io };

const PORT = process.env.PORT || 3000;
httpServer.listen(PORT, () => {
  console.log(`Equipment Emotion Monitor Web Server running on port ${PORT}`);
});