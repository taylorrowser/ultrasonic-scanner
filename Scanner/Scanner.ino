// Uno R3. D8 = PB0. Decode NEC falling edges, including NEC short repeats.
volatile uint32_t received;
volatile bool availableKey,repeatKey;
void edge(uint32_t now) {
static uint32_t prev, bits;
static byte count=32;
uint32_t gap=now-prev;
prev=now;
if(gap>=10400 && gap<=11900 && count==32) {
repeatKey=true;
return;
}
if(gap>=12500 && gap<=14500) {
bits=0;
count=0;
return;
}
if(count>=32) return;
if(gap>=1800 && gap<=2700) bits|=1UL<<count;
else if(gap<800 || gap>1500) {
count=32;
return;
}
if(++count==32 && byte((bits>>16)^(bits>>24))==255) {
received=bits;
repeatKey=false;
availableKey=true;
}
}
ISR(PCINT0_vect) {
if(!(PINB&1)) edge(micros());
}

// Nominal 2048 wave steps/revolution. Widen one stage only while stopped.
const int bounds[]={28,85,171,341,512,768};
int stage=0,limit=bounds[0],polarity=1;
char held=0;
uint32_t lastFrame,previous;
bool hasPrevious=false;
const char actions[]="LRHPS";
uint32_t keys[5],heartbeat,lastStep,lastRead;
int learned=0,pos=0,target=0,phase=0,dir=1;
bool online=false,armed=false,homed=false,sweep=false,learning=false;
int distance=-1;
void off() {
for(int p=2;p<=5;p++) digitalWrite(p,LOW);
}
void stopMotion() {
held=0;
sweep=false;
target=pos;
off();
}
void resetSession() {
stopMotion();
armed=homed=learning=online=false;
pos=target=stage=0;
limit=bounds[0];
}
void report() {
Serial.print("SCAN ");
Serial.print(learning?'K':!armed?'T':!homed?'A':sweep?'S':'M');
Serial.print(' ');
Serial.print(learned);
Serial.print(' ');
Serial.print(homed?pos:0);
Serial.print(' ');
Serial.print(distance);
Serial.print(' ');
Serial.print(stage);
Serial.print(' ');
Serial.println(polarity);
}
void command(char c) {
if(c=='!') {resetSession();return;}
if(c=='?') {
heartbeat=millis();
online=true;
return;
}
if(!online) return;
if(c=='S') {
stopMotion();
learning=false;
} else if(c=='Z') {
stopMotion();
learning=armed=homed=false;
pos=target=stage=0;
limit=bounds[0];
} else if(c=='K' && !armed) {
learned=0;
learning=true;
} else if(c=='A' && !learning && !armed) {
armed=true;
} else if(!armed) return;
else if(c=='V' && !homed && pos==target) {
polarity=-polarity;
held=0;
} else if(c=='+' && homed && !sweep && pos==target && stage<5) {
held=0;
limit=bounds[++stage];
} else if(c=='H' && !homed && target==pos) {
held=0;
pos=target=-limit;
homed=true;
dir=1;
} else if(c=='P' && homed) {
held=0;
if(sweep) stopMotion();
else {
sweep=true;
dir=pos>=limit?-1:pos<=-limit?1:dir;
target=dir*limit;
}
} else if(c=='L'||c=='R') {
if(sweep) stopMotion();
if(target!=pos) return;
int delta=(c=='L'?-6:6);
target=homed?constrain(pos+delta,-limit,limit):constrain(pos+delta,-768,768);
}
}
// A repeat can extend only a recent direction press. Never repeat Play or Home.
void remote(uint32_t code,bool repeat) {
uint32_t now=millis();
if(!online) return;
if(repeat || (hasPrevious && code==previous && now-lastFrame<170)) {
if(held && now-lastFrame<190) {
lastFrame=now;
command(held);
}
if(!repeat) lastFrame=now;
return;
}
held=0;
previous=code;
hasPrevious=true;
lastFrame=now;
for(int i=0;i<learned;i++) {
if(keys[i]!=code) continue;
char action=actions[i];
Serial.print("KEY ");
Serial.println(action);
if(!learning && learned==5 && armed) {
command(action);
if(action=='L'||action=='R') held=action;
}
return;
}
if(learning) {
keys[learned++]=code;
if(learned==5) learning=false;
} else Serial.println("KEY ?");
}
void stepMotor() {
if(!armed || pos==target || millis()-lastStep<10) return;
lastStep=millis();
int delta=target>pos?1:-1;
phase=(phase+polarity*delta+4)%4;
off();
digitalWrite(2+phase,HIGH);
pos+=delta;
if(pos==target) {
if(sweep) {
dir=-dir;
target=dir*limit;
} else off();
}
}
void setup() {
Serial.begin(9600);
for(int p=2;p<=5;p++) pinMode(p,OUTPUT);
off();
pinMode(9,OUTPUT);
pinMode(10,INPUT);
pinMode(8,INPUT);
PCMSK0=1;
PCICR|=1;
}
void loop() {
if(online && millis()-heartbeat>1800) resetSession();
while(Serial.available()) {
char c=Serial.read();
if(c!='?') held=0;
command(c);
}
if(availableKey || repeatKey) {
noInterrupts();
uint32_t code=received;
bool repeat=!availableKey;
availableKey=repeatKey=false;
interrupts();
remote(code,repeat);
}
stepMotor();
if(online && millis()-lastRead>=85) {
lastRead=millis();
digitalWrite(9,HIGH);
delayMicroseconds(10);
digitalWrite(9,LOW);
unsigned long us=pulseIn(10,HIGH,24000);
distance=us?int(us/58):-1;
report();
}
}
