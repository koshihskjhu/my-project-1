# Forsaken 2D

Локальная одиночная 2D-игра на Python и Pygame, вдохновлённая Forsaken. Это
самостоятельный фан-проект, а не оригинальная игра Roblox и не её точная копия.

<img width="1626" height="943" alt="Forsaken 2D screenshot" src="https://github.com/user-attachments/assets/6bdf25a1-0864-4e9a-b7c8-ea33ff301b72" />
<img width="1628" height="947" alt="Forsaken 2D screenshot" src="https://github.com/user-attachments/assets/4deae2cd-315f-4e7d-be87-fc7c550c730b" />
<img width="1636" height="949" alt="Forsaken 2D screenshot" src="https://github.com/user-attachments/assets/9d8fc2fb-dca8-4f3a-b6a8-731f11fbb512" />
<img width="1628" height="942" alt="Forsaken 2D screenshot" src="https://github.com/user-attachments/assets/b27c4556-ae4f-4297-ac82-6f5520de4993" />
<img width="1623" height="922" alt="Forsaken 2D screenshot" src="https://github.com/user-attachments/assets/c4bfedf7-7f06-45d8-92b0-c67bae6b02e5" />

## Запуск

Проверенная конфигурация: Python 3.12 и Pygame 2.6.1.

Из корневой папки проекта установите зависимости и запустите игру:

```text
python -m pip install -r requirements.txt
python src/main.py
```

Для экрана загрузки нужен файл `assets/images/loading.png`.

В корне проекта также находятся готовые Windows-сборки `Forsaken2D.exe` и
`Forsaken2D-Fixed.exe`.

## Текущая игра

- В меню показывается экран загрузки, затем открывается лобби с таймером до
  начала раунда. Инвентарь позволяет выбрать выжившего, убийцу и карту;
  если карту не выбирать, она назначается случайно.
- Доступны 8 выживших: Noob, 007n7, Shedletsky, Guest 1337, Two Time, Chance,
  Elliot и Builderman.
- Доступны 4 убийцы: The Slasher, c00lkidd, John Doe и 1x1x1x1.
- В раунде участвуют выбранный игрок и от 1 до 7 ботов-выживших. В начале
  раунда есть 25% шанс играть за выбранного убийцу.
- Обычный раунд включает пять генераторов. Когда остаётся один выживший,
  включается LMS с таймером и отслеживанием последнего игрока.
- Есть уровни сложности Easy, Normal и Hard, предметы, способности персонажей,
  ИИ выживших и убийцы, наблюдение за выжившими после выбывания игрока и
  меняющаяся по расстоянию музыка.
- Убийцы и выжившие имеют одинаковую базовую скорость ходьбы и бега независимо
  от выбранного убийцы: 2,4 пикселя за кадр при ходьбе и 5,2 при беге (60 FPS).
  Временные ускорения и замедления от способностей и эффектов сохраняются.
- В меню перечислено 19 названий карт, но реализовано четыре разные геометрии:
  Glass Houses, Brandon6875935's Place, Yorick's Resting Place и Horror Hotel.
  Остальные названия используют геометрию Glass Houses с другой цветовой
  палитрой.
- Персонажи и мир отображаются в 2D. Это не официальные 3D-модели или текстуры.

### Способности персонажей

- **Noob:** Bloxy Cola, Slateskin Potion, Ghostburger.
- **007n7:** Dex, Clone, C00lgui, Inject.
- **Shedletsky:** Sword Slash, Fried Chicken.
- **Guest 1337:** Block, Charge, Punch.
- **Two Time:** Sacrificial Dagger, Crouch, Pray, Ritual и пассивная способность
  Undying Devotion.
- **Chance:** Coin Flip, One Shot, Reroll, Hat Fix.
- **Elliot:** Pizza Throw и Rush Hour; Order Up усиливает лечение пиццей по мере
  завершения генераторов.
- **Builderman:** Sentry и Dispenser.

### Способности убийц

- **The Slasher:** Slash, Gashing Wound, Behead, Raging Pace.
- **c00lkidd:** TAG, Corrupt Nature, Walkspeed Override, Pizza Delivery.
- **John Doe:** Digital Footprint, Corrupt Energy, 404 Error.
- **1x1x1x1:** Slash, Mass Infection, Entanglement, Unstable Eye; Rejuvenate
  доступно при подходящих условиях.

## Управление

### Лобби

- `WASD` или стрелки — перемещение.
- `I`, `Tab` или кнопка Inventory — открыть инвентарь. Нажмите на персонажа,
  чтобы выбрать его; стрелки у названия карты переключают карту.
- `Esc` — закрыть инвентарь. Раунд начинается по окончании таймера лобби.

### Во время раунда

- `WASD` или стрелки — движение; `Shift` — бег.
- `E` — начать ремонт генератора; выполняйте этапы задания мышью.
- `Q`, `F`, `R`, `V` — способности выбранного персонажа, если они у него есть.
- Для Two Time: `Q` или левая кнопка мыши — кинжал; `F` — присесть/встать;
  удерживайте `R` для Pray, отпустите, чтобы прекратить.
- Для Builderman: `Q` — Sentry, `F` — Dispenser.
- Для Elliot: `Q` — Pizza Throw, `F` — Rush Hour.
- Для Chance: `Q` — Coin Flip, `F` — One Shot, `R` — Reroll, `V` — Hat Fix.
- Для Guest 1337: `Space` — Punch.
- Если игрок стал убийцей: левая кнопка мыши, `Space` или `Enter` на цифровой
  клавиатуре — основная атака; `Q` / `F` / `R` / `V` — способности убийцы.
- `4` / `5` — использовать аптечку / колу, если предмет есть в инвентаре.
- `P` / `Esc` — пауза; `F11` — полноэкранный режим.
- После выбывания игрока стрелки или `A` / `D` переключают наблюдаемого бота.
- `1` / `2` / `3` — выбрать Easy / Normal / Hard и перезапустить раунд.
- После завершения раунда `R` перезапускает игру; `Enter` возвращает в лобби.

## Ограничения

- Сетевого мультиплеера нет.
- Игра остаётся 2D; полный ростер и все механики оригинала не реализованы.
