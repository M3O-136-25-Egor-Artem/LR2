from typing import List, Callable  

class Effect: 
    def __init__(self, name:str, duration:int, str_bonus=0, agi_bonus=0, int_bonus=0, shield=0, dot=0):  
        self.name=name 
        self.duration=duration 
        self.str_bonus=str_bonus 
        self.agi_bonus=agi_bonus 
        self.int_bonus=int_bonus 
        self.shield=shield 
        self.dot=dot  

    def on_turn_start(self, target:'Human'):  
        if self.dot>0:  
            target.take_damage(self.dot, source="DoT")  
        self.duration-=1  

    def modify_incoming(self, amount:int)->int:  
        if self.shield>0:  
            absorbed=min(self.shield, amount)  
            self.shield-=absorbed  
            amount-=absorbed  
        return amount  

    @property 
    def expired(self)->bool:  
        return self.duration<=0 and self.shield<=0 and self.dot<=0 and self.str_bonus==0 and self.agi_bonus==0 and self.int_bonus==0  

class Item: 
    def __init__(self, name:str, effect:Callable[['Human','Human'],None]):  
        self.name=name  
        self.effect=effect  

    def use(self, user:'Human', target:'Human')->None:  
        self.effect(user, target) 

class Inventory: 
    def __init__(self): 
        self.items: List[Item]=[] 

    def add(self, item:Item)->None:  
        self.items.append(item)  

    def use(self, name:str, user:'Human', target:'Human')->bool:  
        for i, it in enumerate(self.items): 
            if it.name==name:  
                it.use(user, target) 
                self.items.pop(i)  
                return True  
        return False  

class Human:  
    def __init__(self, name:str, level:int, hp:int, mp:int, strength:int, agility:int, intelligence:int):  
        self.name=name  
        self.__level=level  
        self.max_hp=hp  
        self.max_mp=mp  
        self._hp=hp  
        self._mp=mp  
        self._strength=strength  
        self._agility=agility  
        self._intelligence=intelligence  
        self.effects: List[Effect]=[]  
        self.inventory=Inventory()  

    @property  
    def level(self)->int:  
        return self.__level  

    @property  
    def hp(self)->int:  
        return self._hp  

    @hp.setter  
    def hp(self, value:int)->None:  
        self._hp=max(0, min(self.max_hp, int(value))) 

    @property  
    def mp(self)->int:  
        return self._mp  

    @mp.setter  
    def mp(self, value:int)->None:  
        self._mp=max(0, min(self.max_mp, int(value)))  

    @property  
    def is_alive(self)->bool:  
        return self.hp>0  

    @property  
    def strength(self)->int: 
        bonus=sum(e.str_bonus for e in self.effects)  
        return self._strength+bonus  

    @property  
    def agility(self)->int:  
        bonus=sum(e.agi_bonus for e in self.effects)  
        return self._agility+bonus  

    @property  
    def intelligence(self)->int:  
        bonus=sum(e.int_bonus for e in self.effects)  
        return self._intelligence+bonus  

    def add_effect(self, effect:Effect)->None:  
        self.effects.append(effect)  
        print(f"{self.name} получает эффект {effect.name} на {effect.duration} ходов.")  

    def clean_effects(self)->None:  
        self.effects=[e for e in self.effects if not e.expired]  

    def start_turn(self)->None:  
        for e in list(self.effects):  
            e.on_turn_start(self)  
        self.clean_effects()  

    def take_damage(self, amount:int, source:str="удар")->None: 
        modified=amount  
        for e in self.effects:  
            modified=e.modify_incoming(modified)  
        self.hp=self.hp - modified  
        print(f"{self.name} получает {modified} урона ({source}). HP: {self.hp}/{self.max_hp}")  

    def heal(self, amount:int)->None:  
        old=self.hp  
        self.hp=self.hp+amount 
        print(f"{self.name} исцелен на {self.hp-old}. HP: {self.hp}/{self.max_hp}")  

    def spend_mana(self, cost:int)->bool:  
        if self.mp>=cost:  
            self.mp=self.mp-cost  
            return True  
        print(f"{self.name} не хватает MP!")  
        return False  

    def attack(self, target:'Human')->None:  
        dmg=max(1, self.strength)  
        print(f"{self.name} бьёт обычной атакой по {target.name}.")  
        target.take_damage(dmg, source="атака")  

class Warrior(Human):  
    def attack(self, target:'Human')->None:  
        dmg=self.strength+2  
        print(f"{self.name} (Воин) рубит мечом {target.name}.")  
        target.take_damage(dmg, source="удар мечом")  

    def power_strike(self, target:'Human')->None: 
        cost=5  
        if self.spend_mana(cost):  
            dmg=self.strength*2  
            print(f"{self.name} использует 'Мощный удар' по {target.name}.")  
            target.take_damage(dmg, source="Мощный удар")  

class Mage(Human):  
    def attack(self, target:'Human')->None:  
        dmg=self.intelligence  
        print(f"{self.name} (Маг) пускает магический снаряд в {target.name}.")  
        target.take_damage(dmg, source="снаряд")  

    def fireball(self, target:'Human')->None:  
        cost=7  
        if self.spend_mana(cost):  
            dmg=self.intelligence*2+2  
            print(f"{self.name} кидает 'Огненный шар' в {target.name}.")  
            target.take_damage(dmg, source="Огненный шар")  
            target.add_effect(Effect("Горение", duration=2, dot=2))  

class Healer(Human):  
    def attack(self, target:'Human')->None: 
        dmg=max(1, self.strength//2)  
        print(f"{self.name} (Лекарь) слабо атакует {target.name}.")  
        target.take_damage(dmg, source="посох")  

    def heal_ally(self, ally:'Human')->None: 
        cost=6  
        if self.spend_mana(cost):  
            amount=self.intelligence*2+4  
            print(f"{self.name} лечит {ally.name}.")  
            ally.heal(amount)  
        
class Strategy:  
    def act(self, boss:'Boss', party:List[Human])->None:  
        raise NotImplementedError  

class Phase1Strategy(Strategy):  
    def act(self, boss:'Boss', party:List[Human])->None:  
        target=max([p for p in party if p.is_alive], key=lambda x:x.strength, default=None)  
        if target:  
            if boss.mp>=6:  
                boss.mp-=6  
                print(f"{boss.name} выпускает 'Тёмный выстрел' в {target.name}.")  
                target.take_damage(boss.intelligence+3, source="Тёмный выстрел")  
            else:  
                boss.attack(target)  

class Phase2Strategy(Strategy):  
    def act(self, boss:'Boss', party:List[Human])->None: 
        if boss.mp>=8:  
            boss.mp-=8  
            print(f"{boss.name} рычит и обрушивает 'Теневую волну' на пати.")  
            for p in party:  
                if p.is_alive:  
                    p.take_damage(3+boss.intelligence//2, source="Теневая волна") 
                    p.add_effect(Effect("Страх", duration=2, agi_bonus=-1)) 
        else:  
            live=[p for p in party if p.is_alive]  
            if not live:  
                return  
            target=min(live, key=lambda x:x.hp)  
            boss.attack(target)  

class Boss(Human):  
    def __init__(self, name:str):  
        super().__init__(name, level=5, hp=80, mp=25, strength=6, agility=5, intelligence=6)  
        self.strategy: Strategy=Phase1Strategy()  

    def update_strategy(self)->None:  
        if self.hp <= self.max_hp//2:  
            self.strategy=Phase2Strategy()  

    def attack(self, target:'Human')->None:  
        dmg=self.strength+3  
        print(f"{self.name} (Босс) сокрушает {target.name}.")  
        target.take_damage(dmg, source="кулак")  

    def take_turn(self, party:List[Human])->None:  
        self.update_strategy()  
        self.start_turn()  
        self.strategy.act(self, party)  

def demo_battle()->None: 
    w=Warrior("Рагнар", level=3, hp=40, mp=12, strength=7, agility=4, intelligence=2) 
    m=Mage("Люмин", level=3, hp=28, mp=18, strength=2, agility=5, intelligence=8)  
    h=Healer("Айрис", level=3, hp=30, mp=20, strength=3, agility=3, intelligence=7)  
    party=[w,m,h]  

    w.inventory.add(Item("Зелье", lambda u,t: t.heal(12)))  
    h.inventory.add(Item("Щит", lambda u,t: t.add_effect(Effect("Щит", duration=2, shield=10))))  
    m.inventory.add(Item("Эфир", lambda u,t: setattr(t, 'mp', t.mp+8)))  

    boss=Boss("Тёмный Лорд")  
    round_no=1  

    while boss.is_alive and any(p.is_alive for p in party):  
        print(f"\n--- Раунд {round_no} ---")  
        order=[a for a in party+[boss] if a.is_alive]  
        order.sort(key=lambda x:x.agility, reverse=True)  

        for actor in order:  
            if not actor.is_alive or not boss.is_alive:  
                continue  
            if isinstance(actor, Boss):  
                actor.take_turn(party)  
                continue  

            actor.start_turn()  

            if isinstance(actor, Healer):  
                ally=min([p for p in party if p.is_alive], key=lambda x:x.hp)  
                if ally.hp<=12 and actor.mp>=6:  
                    actor.heal_ally(ally)  
                else:  
                    actor.attack(boss)  
            elif isinstance(actor, Mage):  
                if actor.mp>=7:  
                    actor.fireball(boss)  
                else:  
                    if actor.inventory.use("Эфир", actor, actor):  
                        print(f"{actor.name} использует Эфир для восстановления MP.")  
                    else:  
                        actor.attack(boss)  
            elif isinstance(actor, Warrior):  
                if actor.mp>=5:  
                    actor.power_strike(boss)  
                else:  
                    if actor.inventory.use("Зелье", actor, actor):  
                        print(f"{actor.name} выпивает Зелье для лечения.")  
                    else:  
                        actor.attack(boss)  

            if isinstance(actor, Healer):  
                ally=min([p for p in party if p.is_alive], key=lambda x:x.hp)  
                if boss.hp>0 and boss.hp<=boss.max_hp//2 and actor.inventory.use("Щит", actor, ally): 
                    print(f"{actor.name} накладывает Щит на {ally.name}.")  

        round_no+=1  
        if round_no>20:  
            break

    print("\nПобеда!" if boss.hp<=0 else "\nПоражение...") 

if __name__=="__main__":  
    demo_battle()  
