#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "HackableInterface.generated.h"

UINTERFACE(MinimalAPI, BlueprintType)
class UHackableInterface : public UInterface
{
	GENERATED_BODY()
};

/**
 * Abstract contract for anything the player can jack into (doors, cameras, vehicles, city systems).
 * Implement on the actor; do not poll hack state from Tick.
 *
 * UE 5.8 UHT emits empty *_Implementation stubs from GENERATED_BODY() unless those
 * methods are already declared on the interface. Defaults live here — do not redefine
 * them in HackableInterface.cpp (C2084).
 */
class MTLGAME_API IHackableInterface
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	bool CanBeHacked(APawn* InstigatorPawn) const;
	virtual bool CanBeHacked_Implementation(APawn* InstigatorPawn) const
	{
		return InstigatorPawn != nullptr;
	}

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	float GetHackDuration() const;
	virtual float GetHackDuration_Implementation() const
	{
		return 1.5f;
	}

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void StartHack(APawn* InstigatorPawn);
	virtual void StartHack_Implementation(APawn* InstigatorPawn)
	{
		(void)InstigatorPawn;
	}

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void AbortHack(APawn* InstigatorPawn);
	virtual void AbortHack_Implementation(APawn* InstigatorPawn)
	{
		(void)InstigatorPawn;
	}

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void CompleteHack(APawn* InstigatorPawn);
	virtual void CompleteHack_Implementation(APawn* InstigatorPawn)
	{
		(void)InstigatorPawn;
	}
};
