"""Run the embedded AMQTT broker (MQTT 3.1.1) using garden_web/mqtt_broker.yaml."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from yaml.parser import ParserError

from amqtt.broker import Broker
from amqtt.errors import BrokerError, PluginError
from amqtt.utils import read_yaml_config


class Command(BaseCommand):
    help = "Start the AMQTT MQTT broker (run alongside runserver and runmqttbridge)."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "-d",
            "--debug",
            action="store_true",
            help="Verbose broker logging",
        )

    def handle(self, *args, **options) -> None:
        debug = options["debug"]
        formatter = "[%(asctime)s] :: %(levelname)s - %(message)s"
        if debug:
            formatter = "[%(asctime)s] %(name)s:%(lineno)d :: %(levelname)s - %(message)s"
        level = logging.DEBUG if debug else logging.INFO
        logging.basicConfig(level=level, format=formatter)
        logging.getLogger("transitions").setLevel(logging.WARNING)

        config_path = Path(settings.MQTT_BROKER_CONFIG_PATH)
        try:
            config = read_yaml_config(config_path)
        except FileNotFoundError as exc:
            self.stderr.write(self.style.ERROR(f"Broker config not found: {exc}"))
            return
        except ParserError as exc:
            self.stderr.write(self.style.ERROR(f"Invalid YAML: {exc}"))
            return

        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            broker = Broker(config, loop=loop)
        except (BrokerError, PluginError) as exc:
            self.stderr.write(self.style.ERROR(f"Broker failed to start: {exc}"))
            return

        self.stdout.write(
            self.style.SUCCESS(
                f"MQTT broker starting from {config_path} (bind from listeners in YAML)",
            ),
        )
        _ = loop.create_task(broker.start())
        try:
            loop.run_forever()
        except KeyboardInterrupt:
            loop.run_until_complete(broker.shutdown())
        finally:
            loop.close()
