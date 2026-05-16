"""
Test Push Server - WebSocket 推送服务器测试
"""

import pytest
import asyncio
from datetime import datetime

# 由于 websockets 可能未安装，我们创建 mock 类进行单元测试


class MockWebSocket:
    """模拟 WebSocket 客户端"""

    def __init__(self):
        self.messages = []
        self.closed = False

    async def send(self, message):
        self.messages.append(message)

    async def close(self, code=None, reason=None):
        self.closed = True


class TestAlertPublisher:
    """测试预警发布器"""

    def test_get_level_color(self):
        """测试预警级别颜色"""
        from src.python.push_server.alert_publisher import AlertPublisher

        assert AlertPublisher.get_level_color("normal") == "#4CAF50"
        assert AlertPublisher.get_level_color("notice") == "#2196F3"
        assert AlertPublisher.get_level_color("warning") == "#FF9800"
        assert AlertPublisher.get_level_color("urgent") == "#F44336"
        assert AlertPublisher.get_level_color("unknown") == "#9E9E9E"

    def test_get_level_text(self):
        """测试预警级别文本"""
        from src.python.push_server.alert_publisher import AlertPublisher

        assert AlertPublisher.get_level_text("normal") == "正常"
        assert AlertPublisher.get_level_text("notice") == "关注"
        assert AlertPublisher.get_level_text("warning") == "警告"
        assert AlertPublisher.get_level_text("urgent") == "紧急"
        assert AlertPublisher.get_level_text("unknown") == "未知"

    def test_compare_levels(self):
        """测试预警级别比较"""
        from src.python.push_server.alert_publisher import AlertPublisher

        # 正常 < 关注 < 警告 < 紧急
        assert AlertPublisher.compare_levels("normal", "notice") == -1
        assert AlertPublisher.compare_levels("notice", "warning") == -1
        assert AlertPublisher.compare_levels("warning", "urgent") == -1
        assert AlertPublisher.compare_levels("urgent", "warning") == 1
        assert AlertPublisher.compare_levels("notice", "notice") == 0
        assert AlertPublisher.compare_levels("normal", "normal") == 0


class TestHeartbeatManager:
    """测试心跳管理器"""

    @pytest.fixture
    def mock_ws_server(self):
        """创建模拟 WebSocket 服务器"""
        class MockWSServer:
            def __init__(self):
                self.clients = set()
                self.broadcast_count = 0

            async def broadcast(self, message):
                self.broadcast_count += 1

        return MockWSServer()

    @pytest.mark.asyncio
    async def test_register_client(self, mock_ws_server):
        """测试客户端注册"""
        from src.python.push_server.heartbeat_manager import HeartbeatManager

        manager = HeartbeatManager(mock_ws_server, heartbeat_interval=30.0, timeout=90.0)
        await manager.register_client(123)

        assert 123 in manager._clients

    @pytest.mark.asyncio
    async def test_record_heartbeat(self, mock_ws_server):
        """测试记录心跳"""
        from src.python.push_server.heartbeat_manager import HeartbeatManager

        manager = HeartbeatManager(mock_ws_server, heartbeat_interval=30.0, timeout=90.0)
        await manager.register_client(123)
        await manager.record_heartbeat(123)

        assert manager._clients[123].last_heartbeat is not None


class TestClientRegistry:
    """测试客户端注册表"""

    @pytest.mark.asyncio
    async def test_register_client(self):
        """测试注册客户端"""
        from src.python.push_server.client_registry import ClientRegistry

        registry = ClientRegistry()
        record = await registry.register(123, "cli", {"name": "test"})

        assert record.client_id == 123
        assert record.client_type == "cli"
        assert record.metadata["name"] == "test"

    @pytest.mark.asyncio
    async def test_unregister_client(self):
        """测试注销客户端"""
        from src.python.push_server.client_registry import ClientRegistry

        registry = ClientRegistry()
        await registry.register(123, "cli")
        result = await registry.unregister(123)

        assert result is True
        assert await registry.get_client(123) is None

    @pytest.mark.asyncio
    async def test_subscribe_device(self):
        """测试订阅设备"""
        from src.python.push_server.client_registry import ClientRegistry

        registry = ClientRegistry()
        await registry.register(123, "cli")
        await registry.subscribe_device(123, "INF001")

        record = await registry.get_client(123)
        assert "INF001" in record.subscribed_devices

    @pytest.mark.asyncio
    async def test_get_clients_by_type(self):
        """测试按类型获取客户端"""
        from src.python.push_server.client_registry import ClientRegistry

        registry = ClientRegistry()
        await registry.register(123, "cli")
        await registry.register(456, "web")
        await registry.register(789, "cli")

        cli_clients = await registry.get_clients_by_type("cli")
        assert len(cli_clients) == 2

    @pytest.mark.asyncio
    async def test_get_summary(self):
        """测试获取摘要"""
        from src.python.push_server.client_registry import ClientRegistry

        registry = ClientRegistry()
        await registry.register(123, "cli")
        await registry.register(456, "web")

        summary = registry.get_summary()
        assert summary["total"] == 2
        assert summary["by_type"]["cli"] == 1
        assert summary["by_type"]["web"] == 1


class TestPushServerMain:
    """测试推送服务器主类"""

    @pytest.mark.asyncio
    async def test_server_info(self):
        """测试获取服务器信息"""
        from src.python.push_server.push_server_main import PushServer

        server = PushServer(host="localhost", port=8765)
        info = server.get_server_info()

        assert info["host"] == "localhost"
        assert info["port"] == 8765
        assert info["running"] is False
        assert info["auth_enabled"] is False

    @pytest.mark.asyncio
    async def test_create_push_server(self):
        """测试创建推送服务器"""
        from src.python.push_server.push_server_main import PushServer, create_push_server

        # 由于需要真实启动 websockets，我们只测试创建逻辑
        server = PushServer(host="localhost", port=8765)
        assert server.host == "localhost"
        assert server.port == 8765
        assert server.is_running is False